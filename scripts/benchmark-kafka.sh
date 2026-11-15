#!/usr/bin/env bash
set -euo pipefail

python_bin="${PYTHON:-python3}"
bootstrap="${KAFKA_BOOTSTRAP:-localhost:29092}"
events="${EVENTS:-100000}"
consumers="${CONSUMERS:-4}"
trials="${TRIALS:-3}"
rate="${RATE:-}"

args=(
  benchmarks/kafka_throughput.py
  --bootstrap "$bootstrap"
  --events "$events"
  --consumers "$consumers"
  --trials "$trials"
)

if [[ -n "$rate" ]]; then
  args+=(--rate "$rate")
fi

exec "$python_bin" "${args[@]}"
