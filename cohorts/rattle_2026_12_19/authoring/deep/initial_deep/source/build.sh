#!/bin/bash
set -euo pipefail
DIR=$(cd -- "$(dirname -- "$0")" && pwd)
exec "$DIR/rattle-build" "$DIR/main.rt" "$DIR/program" release
