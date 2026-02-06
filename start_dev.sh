#!/bin/bash

# Define ports
BACKEND_PORT=5001
FRONTEND_PORT=3000
FRONTEND_PORT_ALT=3001 # Vite might switch if 3000 is busy

echo "Stopping existing services..."

# Function to kill process on port
kill_port() {
    local port=$1
    local pid=$(lsof -t -i :$port)
    if [ -n "$pid" ]; then
        echo "Killing process on port $port (PID: $pid)..."
        kill -9 $pid
    fi
}

kill_port $BACKEND_PORT
kill_port $FRONTEND_PORT
kill_port $FRONTEND_PORT_ALT

# Also try to find by process name to be sure (optional but safer for background jobs)
# pkill -f "python backend/app.py"
# pkill -f "vite"

echo "Starting Backend..."
# Check for venv
if [ -d "backend/venv" ]; then
    PYTHON_CMD="backend/venv/bin/python"
else
    echo "Warning: Virtual environment not found at backend/venv. Using system python."
    PYTHON_CMD="python3"
fi

# Run backend in background
nohup $PYTHON_CMD backend/app.py > backend.log 2>&1 &
echo "Backend started (pid $!). Logs: backend.log"

echo "Starting Frontend..."
cd frontend
nohup npm run dev > ../frontend.log 2>&1 &
echo "Frontend started (pid $!). Logs: frontend.log"
cd ..

echo "Services are starting up..."
echo "Backend: http://localhost:5001"
echo "Frontend: http://localhost:3000 (or 3001)"
