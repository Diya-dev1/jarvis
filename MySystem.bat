@echo off
cd /d "%~dp0"
py -3.13 update.py
start "" pyw -3.13 mysystem_app.py
