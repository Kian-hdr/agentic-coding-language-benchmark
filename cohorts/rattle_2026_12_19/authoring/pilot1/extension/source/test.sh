#!/bin/sh
set -eu
cd "$(dirname "$0")"
./rattle-build tests.rt tests release
./tests
./run.sh example_request.json
