@echo off
echo Starting Telephone Agent System...
echo ==============================

echo Starting Phone Agent...
start "Phone Agent" cmd /k "cd /d phone_agent && npm start"

echo Waiting 5 seconds before starting frontend...
timeout /t 5 /nobreak >nul

echo Starting Frontend...
start "Frontend" cmd /k "cd /d frontend && npm run dev"

echo Waiting 5 seconds before starting computer agent...
timeout /t 5 /nobreak >nul

echo Starting Computer Agent...
start "Computer Agent" cmd /k "cd /d computer_agent && python main.py"

echo All services started!
echo =====================
echo Phone Agent: Running in separate window
echo Frontend: Running in separate window  
echo Computer Agent: Running in separate window
echo.
echo Press any key to exit this script (services will continue running)...
pause >nul