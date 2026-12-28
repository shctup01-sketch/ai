#!/bin/bash
# Kept for old notes: game sheets for auto-rigged ids now come from wsheets.py (bare-handed body + one layer per weapon item).
#   bash tools/autorig/sheets.sh <id> [<id> ...]  ==  python3 tools/autorig/wsheets.py <id> [<id> ...]
exec python3 "$(cd "$(dirname "$0")" && pwd)/wsheets.py" "$@"
