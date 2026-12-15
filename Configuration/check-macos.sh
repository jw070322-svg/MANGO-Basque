#!/bin/sh
# Invoke explicitly with sh after extracting; this needs no execute bit.
set -eu
base=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
exec python3 -I -B "$base/check_unix.py" macos "$@"
