@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || exit /b 1
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
pushd frontend || exit /b 1
if not exist node_modules (
  call npm.cmd ci || exit /b 1
)
call npm.cmd run build || exit /b 1
popd
.venv\Scripts\python.exe backend\manage.py collectstatic --noinput || exit /b 1
.venv\Scripts\python.exe backend\manage.py migrate || exit /b 1
.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8353
