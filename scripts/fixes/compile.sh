#!/bin/bash
# usage: compile.sh CHIP SOURCE   compiles one file for iOS 17 with the settings of Apple's build; SOURCE is TREE/LIBRARY/PATH, such as fixed/WebCore/dom/Element.cpp, and the result is objects/CHIP/SOURCE.o
# With precompiled.cpp or precompiled.mm as PATH it prepares the headers that every file of the library starts with.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=${FIXES_FOLDER:-$here/../../build/fixes}

chip=$1 source=$2
tree=${source%%/*}
path=${source#*/}
library=${path%%/*}
file=${path#*/}

sdk=$(xcrun --sdk iphoneos --show-sdk-path)
root=$work/$tree/Source
products=$work/products/Release-iphoneos
linked=$work/headers/$tree
webrtc=$work/original/Source/ThirdParty/libwebrtc/Source
object=$work/objects/$chip/$source.o
prepared=$work/precompiled/$chip/$tree/$library.${file##*.}.pch

case $path in
    WebCore/generated/*) input=$products/DerivedSources/WebCore/${file#*/} ;;
    WebKit/generated/*) input=$work/generated/$tree/${file#*/} ;;
    ANGLE/*) input=$root/ThirdParty/$path ;;
    *) input=$root/$path ;;
esac

language=(-x c++)
[ "${file##*.}" = mm ] && language=(-x objective-c++ -fobjc-weak -fno-objc-arc)

settings=(
    -target "$chip-apple-ios17.0" -isysroot "$sdk" -std=c++2a -stdlib=libc++ -Os
    -fno-exceptions -fno-rtti -fvisibility=hidden -fvisibility-inlines-hidden -fno-threadsafe-statics
    -fstrict-aliasing -fno-common -fpascal-strings -fno-stack-protector -fno-stack-check
    -mno-outline -mno-global-merge -Xclang -fno-split-cold-code
    -fmacro-prefix-map="$work/=" -w -ferror-limit=8 -DNDEBUG
)

webkit=(
    -fno-cxx-modules -Wno-error -Wno-c++11-narrowing -Wno-missing-template-arg-list-after-template-kw
    -DBUILDING_WEBKIT -DGL_SILENCE_DEPRECATION=1 -DGLES_SILENCE_DEPRECATION=1
    -DENABLE_TOUCH_EVENTS=1 -DENABLE_IOS_TOUCH_EVENTS=1 -DENABLE_IOS_GESTURE_EVENTS=1 -DENABLE_PDF_PLUGIN=1 -DHAVE_MACH_EXCEPTIONS=1
)

shared=(
    -I"$products/DerivedSources/WebCore" -I"$products/usr/local/include" -I"$work/headers/common/angle"
    -I"$webrtc/third_party/abseil-cpp" -I"$webrtc/webrtc" -I"$webrtc/third_party/libwebm/webm_parser/include"
    -isystem "$here/headers/system" -isystem "$sdk/usr/include/libxml2" -isystem "$sdk/usr/include/libxslt" -F"$products"
)

case $library in
    WebCore)
        settings+=("${webkit[@]}")
        folders=(-I"$here/headers" -I"$work/headers/common" -I"$linked" -I"$linked/WebCore" -I"$root/WebCore" -I"$root/WebCore/PAL" "${shared[@]}")
        ;;
    WebKit)
        settings+=("${webkit[@]}" -DENABLE_LOGD_BLOCKING_IN_WEBCONTENT=1 -DHAVE_NW_ACTIVITY=1)
        folders=(-I"$linked/WebKit" -I"$here/headers" -I"$work/headers/common" -I"$linked" -I"$root/WebKit" -I"$root/WebCore/PAL" -I"$work/generated/original" "${shared[@]}" -idirafter "$linked/WebCore")
        ;;
    ANGLE)
        angle=$root/ThirdParty/ANGLE
        settings+=(-fmacro-prefix-map="$work/$tree/=" -DLIBGLESV2_IMPLEMENTATION -DLIBANGLE_IMPLEMENTATION -DANGLE_CAPTURE_ENABLED=0 -DANGLE_ENABLE_METAL -DANGLE_METAL_XCODE_BUILDS_SHADERS -DANGLE_ENABLE_METAL_OWNERSHIP_IDENTITY)
        folders=(-I"$here/headers" -I"$angle/WebKit" -I"$angle/include" -I"$angle/src" -I"$angle/src/common/base" -I"$angle/src/common/third_party/xxhash" -I"$angle/third_party/zlib/google")
        ;;
esac

if [[ $file = precompiled.* ]]; then
    mkdir -p "$(dirname "$prepared")"
    language[1]+=-header
    exec nice xcrun clang "${language[@]}" "${settings[@]}" "${folders[@]}" "$here/headers/${library}Precompiled.h" -o "$prepared"
fi

start=()
[ "$library" = ANGLE ] || start=(-include-pch "$prepared")

if [ "$library" = WebKit ] && [ "${file##*.}" = mm ] && grep -q '^#if !__has_feature(objc_arc)' "$input"; then
    language=(-x objective-c++ -fobjc-weak -fobjc-arc)
    start=(-include "$here/headers/WebKitPrecompiled.h")
fi

for header in $(awk -v path="$path" '$1 == path { for (field = 2; field <= NF; field++) print $field }' "$here/functions/extra-headers.txt"); do
    start+=(-include "$header")
done

mkdir -p "$(dirname "$object")"
if nice xcrun clang "${language[@]}" "${settings[@]}" ${start[@]+"${start[@]}"} "${folders[@]}" -c "$input" -o "$object.new" 2> "$object.log"; then
    mv "$object.new" "$object"
    rm "$object.log"
else
    echo "failed: $chip $source"
    grep 'error:' "$object.log" | head -3
    exit 1
fi
