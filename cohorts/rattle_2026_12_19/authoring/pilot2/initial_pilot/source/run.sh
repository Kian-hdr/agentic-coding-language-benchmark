#!/bin/sh
set -eu
exec "$(dirname "$0")/program" "$1"
