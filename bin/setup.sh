#!/bin/sh
# Create the private Python environment and install the engine packages.
# Run this by hand, or let bin/neutrino run it on first use.
set -eu
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_env.sh"
engine_ensure_env
