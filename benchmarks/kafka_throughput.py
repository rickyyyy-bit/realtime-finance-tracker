"""Local synthetic Kafka throughput and produce-to-consume latency benchmark."""

from __future__ import annotations

import argparse
import json
import statistics
import threading
import time
import uuid

from kafka import KafkaConsumer, KafkaProducer, TopicPartition
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[min(int(len(ordered) * fraction), len(ordered) - 1)]


def run_trial(
    bootstrap: str,
    topic: str,
    events: int,
    consumers: int,
    target_rate: int | None,
) -> dict[str, float]:
    run_id = uuid.uuid4().hex
    ready = threading.Barrier(consumers + 1)
    start = threading.Event()
    stop = threading.Event()
    lock = threading.Lock()
    latencies_ms: list[float] = []
    consumed = 0
    finished_at = 0

    def consume(partition: int) -> None:
        nonlocal consumed, finished_at
        client = KafkaConsumer(
            bootstrap_servers=bootstrap,
            enable_auto_commit=False,
            value_deserializer=lambda raw: json.loads(raw),
            consumer_timeout_ms=30_000,
        )
        topic_partition = TopicPartition(topic, partition)
        client.assign([topic_partition])
        client.seek_to_end(topic_partition)
        ready.wait()
        start.wait()
        while not stop.is_set():
            batches = client.poll(timeout_ms=100)
            for messages in batches.values():
                for message in messages:
                    event = message.value
                    if event["run_id"] != run_id:
                        continue
                    latency = (time.perf_counter_ns() - event["produced_ns"]) / 1_000_000
                    with lock:
                        latencies_ms.append(latency)
                        consumed += 1
                        if consumed == events:
                            finished_at = time.perf_counter_ns()
                            stop.set()
                            break
        client.close()

    threads = [
        threading.Thread(target=consume, args=(partition,), daemon=True)
        for partition in range(consumers)
    ]
    for thread in threads:
        thread.start()
    ready.wait(timeout=30)

    producer = KafkaProducer(
        bootstrap_servers=bootstrap,
        acks="all",
        linger_ms=5,
        batch_size=65_536,
        compression_type="gzip",
        value_serializer=lambda value: json.dumps(value).encode(),
    )
    started_at = time.perf_counter_ns()
    start.set()
    futures = []
    for index in range(events):
        if target_rate:
            target_ns = started_at + (index * 1_000_000_000 // target_rate)
            while (remaining_ns := target_ns - time.perf_counter_ns()) > 0:
                time.sleep(remaining_ns / 1_000_000_000)
        produced_ns = time.perf_counter_ns()
        futures.append(
            producer.send(
                topic,
                key=str(index % consumers).encode(),
                value={"run_id": run_id, "sequence": index, "produced_ns": produced_ns},
            )
        )
    production_finished_at = time.perf_counter_ns()
    for future in futures:
        future.get(timeout=120)
    producer.flush()

    for thread in threads:
        thread.join(timeout=35)
    producer.close()
    if consumed != events:
        raise RuntimeError(f"expected {events} events, consumed {consumed}")

    elapsed_seconds = (finished_at - started_at) / 1_000_000_000
    production_seconds = (production_finished_at - started_at) / 1_000_000_000
    return {
        "events_per_second": events / elapsed_seconds,
        "producer_events_per_second": events / production_seconds,
        "median_latency_ms": statistics.median(latencies_ms),
        "p95_latency_ms": percentile(latencies_ms, 0.95),
        "p99_latency_ms": percentile(latencies_ms, 0.99),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bootstrap", default="localhost:9092")
    parser.add_argument("--topic", default="transaction-created-benchmark")
    parser.add_argument("--events", type=int, default=20_000)
    parser.add_argument("--consumers", type=int, default=4)
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument(
        "--rate",
        type=int,
        help="Target producer events/sec; omit to run at maximum producer speed",
    )
    parser.add_argument("--skip-topic-create", action="store_true")
    args = parser.parse_args()

    if not args.skip_topic_create:
        admin = KafkaAdminClient(bootstrap_servers=args.bootstrap)
        try:
            admin.create_topics(
                [NewTopic(args.topic, num_partitions=args.consumers, replication_factor=1)]
            )
        except TopicAlreadyExistsError:
            pass
        finally:
            admin.close()

    results = []
    for trial in range(1, args.trials + 1):
        result = run_trial(args.bootstrap, args.topic, args.events, args.consumers, args.rate)
        results.append(result)
        print(f"trial {trial}: {json.dumps(result, sort_keys=True)}")

    print(
        "median: "
        + json.dumps(
            {
                key: statistics.median(result[key] for result in results)
                for key in results[0]
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
