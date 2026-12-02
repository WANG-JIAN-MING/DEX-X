#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${JAVA_HOME:=/usr/lib/jvm/java-21-openjdk}"
export JAVA_HOME
src=.local/DexKit
rev=ffa6c51c38fe3ecfddb18d8949c30c48dbfbfd6a
if [ ! -d "$src/.git" ]; then
 mkdir -p .local
 git clone --depth 1 --branch 2.2.0 https://github.com/LuckyPray/DexKit.git "$src"
fi
[ "$(git -C "$src" rev-parse HEAD)" = "$rev" ] || { echo 'DexKit revision mismatch' >&2; exit 1; }
cmake -S "$src/dexkit/src/main/cpp" -B .local/native -G Ninja -DCMAKE_BUILD_TYPE=Release -DDEXKIT_ENABLE_INTERNAL_METRICS=OFF -DDEXKIT_ENABLE_INTERNAL_METRICS_API=OFF
cmake --build .local/native --target dexkit -j "${DEX_JOBS:-2}"
