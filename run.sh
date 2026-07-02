#!/bin/bash
set -e

docker compose up -d
sleep 7
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
