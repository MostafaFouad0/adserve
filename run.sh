#!/bin/bash
set -e

docker compose up -d
sleep 7
uv run uvicorn app.main:app --reload
