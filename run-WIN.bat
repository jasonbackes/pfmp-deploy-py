@echo off
REM PFMP Deploy Python — Windows launcher

if exist .venv\Scripts\python.exe (
    .venv\Scripts\python -m pfmp_deploy.web.app
) else (
    python -m pfmp_deploy.web.app
)
