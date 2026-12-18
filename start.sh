#!/usr/bin/env bash
# Cross-platform local server launcher. Requires Python 3.10+.
set -euo pipefail
cd "$(dirname "$0")"
exec python3 app.py --local "$@"
