#!/bin/bash
# Linux：运行从源码启动（首次会建 .venv 并装依赖）
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install -r requirements.txt; }
exec .venv/bin/python engine/main.py --open
