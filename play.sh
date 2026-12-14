#!/bin/sh
# Double-click or run ./play.sh to start Ruthie's Casino.
cd "$(dirname "$0")" && exec python3 ruthies_casino.py "$@"
