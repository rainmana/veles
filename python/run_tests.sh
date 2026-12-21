#!/usr/bin/env sh
# Modified by Alec Akin (rainmana) for the Veles fork.
set -eu
cd "$(dirname "$0")"
exec python3 -m unittest discover "$@"
