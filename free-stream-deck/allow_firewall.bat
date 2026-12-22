@echo off
setlocal
echo ========================================================
echo  Free Stream Deck - Windows Firewall Port 5000 Helper
echo ========================================================
echo.
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Administrator privileges are required.
    echo     Right-click allow_firewall.bat and select:
    echo     'Run as administrator'
    echo.
    pause
    exit /b 1
)
echo Removing any existing rule named 'Free Stream Deck (Port 5000)'...
netsh advfirewall firewall delete rule name="Free Stream Deck (Port 5000)" >nul 2>&1
echo Adding inbound TCP rule for port 5000 (Private profile)...
netsh advfirewall firewall add rule name="Free Stream Deck (Port 5000)" dir=in action=allow protocol=TCP localport=5000 profile=private
if %errorlevel% equ 0 (
    echo.
    echo [OK] Port 5000 is now allowed on Private networks.
    echo      You can now connect from your iPhone on the same Wi-Fi.
) else (
    echo.
    echo [ERROR] Failed to add firewall rule.
)
echo.
pause
