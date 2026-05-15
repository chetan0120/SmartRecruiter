#!/bin/bash
# Start both backend and frontend servers

echo "Starting SmartRecruit Platform..."

# Start backend in background
echo "Starting backend server..."
cd backend
python manage.py runserver > ../backend.log 2>&1 &
BACKEND_PID=$!
echo "Backend started (PID: $BACKEND_PID)"

# Wait a bit for backend to start
sleep 3

# Start frontend
echo "Starting frontend server..."
cd ..
python start_frontend.py &
FRONTEND_PID=$!
echo "Frontend started (PID: $FRONTEND_PID)"

echo ""
echo "=========================================="
echo "Servers are running!"
echo "=========================================="
echo "Backend:  http://127.0.0.1:8000"
echo "Frontend: http://localhost:3000"
echo "API Docs: http://127.0.0.1:8000/swagger/"
echo ""
echo "Press CTRL+C to stop all servers"
echo "=========================================="

# Wait for interrupt
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait

