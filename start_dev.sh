#!/bin/bash

# Always anchor paths to the repo root so the script works from anywhere.
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

# Define ports
BACKEND_PORT=5001
FRONTEND_PORT=3000
FRONTEND_PORT_ALT=3001 # Vite might switch if 3000 is busy

BACKEND_LOG="$ROOT_DIR/backend/backend.log"
FRONTEND_LOG="$ROOT_DIR/frontend.log"

echo "Stopping existing services..."

# Function to kill process on port
kill_port() {
    local port=$1
    local pids
    pids=$(lsof -t -i :$port 2>/dev/null)
    if [ -n "$pids" ]; then
        echo "Killing process on port $port (PID: $pids)..."
        kill -9 $pids 2>/dev/null || true
    fi
}

kill_port $BACKEND_PORT
kill_port $FRONTEND_PORT
kill_port $FRONTEND_PORT_ALT

echo "Starting Backend..."
# Check for venv
if [ -d "$ROOT_DIR/backend/venv" ]; then
    PYTHON_CMD="$ROOT_DIR/backend/venv/bin/python"
else
    echo "Warning: Virtual environment not found at $ROOT_DIR/backend/venv. Using system python."
    PYTHON_CMD="python3"
fi

# Run backend in background (no auto-restart; use this script to bounce)
PYTHONUNBUFFERED=1 nohup "$PYTHON_CMD" -u "$ROOT_DIR/backend/app.py" > "$BACKEND_LOG" 2>&1 &
BACKEND_PID=$!
echo "Backend started (pid $BACKEND_PID). Logs: $BACKEND_LOG"

echo "Starting Frontend..."
cd "$ROOT_DIR/frontend"
nohup npm run dev -- --host 0.0.0.0 --port 3000 > "$FRONTEND_LOG" 2>&1 &
FRONTEND_PID=$!
echo "Frontend started (pid $FRONTEND_PID). Logs: $FRONTEND_LOG"
cd "$ROOT_DIR"

echo "Services are starting up..."
echo "Backend: http://localhost:5001"
echo "Frontend: http://localhost:3000 (or 3001)"
