#!/bin/sh
# PFMP Deploy Python — Linux launcher

if [ -x .venv/bin/python ]; then
    .venv/bin/python -m pfmp_deploy.web.app
else
    python3 -m pfmp_deploy.web.app
fi
