#!/usr/bin/env bash
# Start Curler — backend + frontend

ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "Starting Curler backend…"
cd "$ROOT/backend"
source .venv/bin/activate
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

echo "Starting Curler frontend…"
cd "$ROOT/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "╔══════════════════════════════════╗"
echo "║  Curler is running               ║"
echo "║  http://localhost:5173           ║"
echo "╚══════════════════════════════════╝"
echo ""
echo "Press Ctrl+C to stop."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" SIGINT SIGTERM
wait
