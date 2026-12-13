#!/bin/sh
# Nisekoi 手环移植 构建脚本
# （/sdcard 不支持软链接，故编译在 ext4 工作区进行，与 DONARE 工程同一方案）
#   sh build.sh            开发包
#   sh build.sh release    发布包（需 sign/ 证书）
set -e
cd "$(dirname "$0")"
SRC="$PWD"
WORK=/root/vela-build/nisekoi
mkdir -p "$WORK"

# 同步工程（保留 WORK 里的 node_modules）
rm -rf "$WORK/src" "$WORK/dist" "$WORK/build" "$WORK/sign"
cp -a build/src build/package.json "$WORK"/
[ -d sign ] && cp -a sign "$WORK"/

cd "$WORK"
if [ "$1" = "release" ]; then
  shift
  aiot release "$@"
else
  aiot build "$@"
fi

mkdir -p "$SRC/dist"
cp -f "$WORK"/dist/*.rpk "$SRC/dist/" 2>/dev/null || true
printf '\n产物:\n'
ls -lh "$SRC"/dist/*.rpk 2>/dev/null || echo "（无 rpk）"
