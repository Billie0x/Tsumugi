#!/bin/bash
# usage: test-app.sh [App|Permissions]   builds build/TsumugiTest.tipa, an ordinary app that uses the system's WebKit, or build/TsumugiPermissionsTest.tipa, a browser that tests/Permissions/run.py steers
set -euo pipefail
cd "$(dirname "$0")/.."

folder=tests/${1:-App}
name=$(plutil -extract CFBundleExecutable raw $folder/Info.plist)
app=build/app/Payload/$name.app
rm -rf build/app build/$name.tipa && mkdir -p $app

xcrun -sdk iphoneos clang -fobjc-arc -Wall -Wno-deprecated-declarations -target arm64-apple-ios14.0 $folder/main.m -framework UIKit -framework WebKit -framework SafariServices -framework Security -framework Foundation -o $app/$name
cp $folder/Info.plist $app/
[ ! -e $folder/page.html ] || cp $folder/page.html $app/
ldid -S$folder/entitlements.plist $app/$name

(cd build/app && zip -q1r ../$name.tipa Payload)
