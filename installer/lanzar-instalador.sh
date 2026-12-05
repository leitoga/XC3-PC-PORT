#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
exec ./xc3-installer "$@"
