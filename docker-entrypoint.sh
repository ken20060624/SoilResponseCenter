#!/bin/bash
set -e

# Setup persistent directory structures for logging and reports
mkdir -p logs
mkdir -p reports

# Execute the container command (CMD)
exec "$@"
