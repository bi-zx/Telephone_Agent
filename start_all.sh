#!/bin/bash

echo "Starting Telephone Agent System..."
echo "=============================="

# Start Phone Agent in background
echo "Starting Phone Agent..."
cd phone_agent
nohup npm start > ../logs/phone_agent.log 2>&1 &
PHONE_PID=$!
echo "Phone Agent started with PID: $PHONE_PID"
cd ..

# Wait 5 seconds
echo "Waiting 5 seconds before starting frontend..."
sleep 5

# Start Frontend in background
echo "Starting Frontend..."
cd frontend
nohup npm run dev > ../logs/frontend.log 2>&1 &
FRONTEND_PID=$!
echo "Frontend started with PID: $FRONTEND_PID"
cd ..

# Wait 5 seconds
echo "Waiting 5 seconds before starting computer agent..."
sleep 5

# Start Computer Agent in background
echo "Starting Computer Agent..."
cd computer_agent
nohup python main.py > ../logs/computer_agent.log 2>&1 &
COMPUTER_PID=$!
echo "Computer Agent started with PID: $COMPUTER_PID"
cd ..

echo ""
echo "All services started!"
echo "===================="
echo "Phone Agent PID: $PHONE_PID (log: logs/phone_agent.log)"
echo "Frontend PID: $FRONTEND_PID (log: logs/frontend.log)"
echo "Computer Agent PID: $COMPUTER_PID (log: logs/computer_agent.log)"
echo ""
echo "To stop all services, run:"
echo "kill $PHONE_PID $FRONTEND_PID $COMPUTER_PID"
echo ""
echo "Press Ctrl+C to exit this script (services will continue running)"

# Keep script running to show status
trap 'echo "Script interrupted. Services are still running in background."' INT
while true; do
    sleep 1
done