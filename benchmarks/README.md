# Kafka benchmark

This synthetic local benchmark sends timestamped JSON events to a four-partition
Kafka topic and consumes each partition concurrently. Completion throughput is
measured from the first produce call until the final event is consumed. Producer
rate is measured over the send interval. Latency is measured for each event from
immediately before `send()` until receipt by a consumer.

Run after starting a local Kafka broker:

```powershell
python benchmarks/kafka_throughput.py --events 20000 --consumers 4 --trials 3
```

For steady-state latency below saturation:

```powershell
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
