#!/bin/bash

set -e

uv run alembic upgrade head

uv run python -m bin.api &
PID_api=$!
uv run python -m bin.outbox &
PID_outbox=$!

wait $PID_api $PID_outbox