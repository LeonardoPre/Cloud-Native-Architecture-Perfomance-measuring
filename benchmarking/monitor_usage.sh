#!/bin/bash

DURATION=$1
LOGFILE=$2

if [ -z "$DURATION" ] || [ -z "$LOGFILE" ]; then
  echo "Usage: $0 <duration_in_seconds> <output_csv_file>"
  exit 1
fi

echo "timestamp,namespace,pod,cpu_cores,memory_bytes" > "$LOGFILE"

START=$(date +%s)

while true; do
  NOW=$(date +%s)
  ELAPSED=$((NOW - START))

  if [ "$ELAPSED" -ge "$DURATION" ]; then
    echo "Done. Logged for $DURATION seconds." >> "$LOGFILE"
    break
  fi

  TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S")

  kubectl top pods -A --no-headers | while read -r line; do
    NAMESPACE=$(echo "$line" | awk '{print $1}')
    POD=$(echo "$line" | awk '{print $2}')
    CPU=$(echo "$line" | awk '{print $3}')
    MEM=$(echo "$line" | awk '{print $4}')
    echo "$TIMESTAMP,$NAMESPACE,$POD,$CPU,$MEM" >> "$LOGFILE"
  done

  sleep 1
done
