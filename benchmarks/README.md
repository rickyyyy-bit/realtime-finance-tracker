# Kafka benchmark

This synthetic local benchmark sends timestamped JSON events to a four-partition
Kafka topic and consumes each partition concurrently. Throughput is measured from
the first produce call until the final event is consumed. Latency is measured for
each event from immediately before `send()` until receipt by a consumer.

Run after starting a local Kafka broker:

```powershell
python benchmarks/kafka_throughput.py --events 20000 --consumers 4 --trials 3
```

## Recorded local result

Run on 25 July 2026 with Apache Kafka 3.9.0 in single-node KRaft mode, four
partitions, four consumer threads, and three trials of 20,000 events:

| Metric | Median across trials |
|---|---:|
| Throughput | 29,063 events/sec |
| Per-event median latency | 174 ms |
| Per-event p95 latency | 265 ms |

Individual trial throughput was 29,614, 25,906, and 29,063 events/sec. Individual
p95 latency was 265, 269, and 133 ms. These are local synthetic broker-path results,
not production measurements and not a benchmark of database-backed event handlers.
