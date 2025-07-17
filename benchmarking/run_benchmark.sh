#!/bin/bash

TARGET_HOST="http://aa9c464654d8c449596aa647cdc3d3cb-1286329481.eu-central-1.elb.amazonaws.com:8080"

declare -a TESTS=(
  "base locustfile_base.py 1800"
  "spike locustfile_spike.py 300"
  "stress locustfile_stress.py 1800"
)

for ENTRY in "${TESTS[@]}"; do
  read -r NAME FILE DURATION <<< "$ENTRY"
  CSV_NAME="benchmark_${NAME}"
  LOGFILE="${CSV_NAME}_cpu_mem_usage.csv"

  echo "=== Running benchmark: $NAME for $DURATION seconds ==="

  nohup bash -c "TARGET_HOST=${TARGET_HOST} CSV=${CSV_NAME} locust -f ${FILE} --headless --run-time ${DURATION}s --csv=${CSV_NAME}" > "${CSV_NAME}_locust.out" 2>&1 &

  bash monitor_usage.sh "$DURATION" "$LOGFILE" &

  sleep "$DURATION"

  echo "=== Benchmark $NAME finished ==="
done

