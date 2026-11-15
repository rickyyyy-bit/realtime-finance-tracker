# Kafka benchmark

This synthetic local benchmark sends timestamped JSON events to a four-partition
Kafka topic and consumes each partition concurrently. Completion throughput is
measured from the first produce call until the final event is consumed. Producer
rate is measured over the send interval. Latency is measured for each event from
immediately before `send()` until receipt by a consumer.

## Linux quick start

The Make targets start Kafka through Docker Compose and run the shell harness:

```bash
make benchmark-up
make benchmark-steady
make benchmark-saturation
make benchmark-down
```

The equivalent commands, with all benchmark inputs visible, are:

```bash
docker compose up -d kafka
KAFKA_BOOTSTRAP=localhost:29092 EVENTS=100000 TRIALS=3 RATE=20000 \
  bash ./scripts/benchmark-kafka.sh
KAFKA_BOOTSTRAP=localhost:29092 EVENTS=20000 TRIALS=5 \
  bash ./scripts/benchmark-kafka.sh
docker compose down
```

Run directly after starting another local Kafka broker:

```bash
python benchmarks/kafka_throughput.py --events 20000 --consumers 4 --trials 3
```

For steady-state latency below saturation:

```bash
python benchmarks/kafka_throughput.py --events 100000 --consumers 4 --trials 3 --rate 20000
```

## Recorded local results

Run on 25 July 2026 with Apache Kafka 3.9.0 in single-node KRaft mode, four
partitions, and four consumer threads:

| Mode | Events/trial | Trials | Producer rate | Completion throughput | Median latency | p95 latency |
|---|---:|---:|---:|---:|---:|---:|
| Steady state, 20k/sec target | 100,000 | 3 | 19,911/sec | 19,780/sec | 15.5 ms | 95.6 ms |
| Unthrottled saturation | 20,000 | 5 | 38,945/sec | 31,677/sec | 160.1 ms | 197.0 ms |

The saturation producer briefly outruns consumption, so events queue and latency
rises. Steady state keeps ingress below that burst capacity and is the meaningful
real-time latency measurement. These are local synthetic broker-path results, not
production measurements and not a benchmark of database-backed event handlers.

## Linux tuning experiments

No Linux tuning was applied to the recorded result above. Do not compare a tuned
run with the baseline unless every other input remains fixed. Useful controlled
experiments include:

```bash
# Record the current descriptor limit; raise it only if the broker reports exhaustion.
ulimit -n
ulimit -n 65536

# Pin the benchmark client to CPUs 2-3 and record the topology with the result.
lscpu
taskset --cpu-list 2-3 make benchmark-steady

# Apply a reproducible memory ceiling to the Compose services.
docker compose --compatibility up -d
docker stats --no-stream
```

CPU affinity can reduce scheduler migration noise, but may hurt throughput if too
few cores are assigned. A descriptor-limit change should have no effect unless the
previous limit was reached. A memory cap can expose garbage-collection or paging
effects. These are hypotheses to test, not claims about the recorded measurements.
