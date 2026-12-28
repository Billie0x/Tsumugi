#!/bin/bash
# usage: test-rules.sh   checks on this Mac which settings a website gets, and what the settings page shows and stores
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/tests

xcrun clang -fobjc-arc -Wall -Wextra -framework Foundation -framework CFNetwork -licucore tests/Rules/main.m Preferences/Helpers/TsumugiValues.m Preferences/Helpers/TsumugiWebsite.m Shared/TsumugiSettings/Tsumugi{Settings,Rules,Identity}.m -o build/tests/rules
build/tests/rules
