#!/bin/bash
# Build from the repository root in a fresh checkout on macOS.
set -euo pipefail
case "$(uname -m)" in
  arm64)
    arch=aarch64
    digest=3a6941beec77f6dae5163b514498f3e802557e9a19c1147d5c8654a327c7c273 ;;
  x86_64)
    arch=x86_64
    digest=f6096ca557084ef3f7f40ee1b5cf45e4ee0d751c46fd9176404656a0fc68e1d9 ;;
  *) exit 1 ;;
esac
mkdir -p build/deps
cd build/deps
curl -fsSL --retry 3 -o python.tar.zst \
  "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.14.11%2B20261215-$arch-apple-darwin-pgo%2Blto-full.tar.zst"
echo "$digest  python.tar.zst" | shasum -a 256 -c -
zstd -dc python.tar.zst | tar -xf - python/install python/licenses
curl -fsSL --retry 3 -o msgpack.tar.gz \
  https://github.com/msgpack/msgpack-c/releases/download/cpp-8.0.0/msgpack-cxx-8.0.0.tar.gz
echo '4a3c0c0ac55ef4456c2d0b93c21b5d105aa3a8f21ef8fa9758550feaf989b92f  msgpack.tar.gz' | shasum -a 256 -c -
tar -xzf msgpack.tar.gz
cd ../..
py="$PWD/build/deps/python/install/bin/python3"
"$py" -m pip install --only-binary=:all: --no-compile -r python/requirements.txt
qt="$(brew --prefix qt@5)"
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="$qt;$(brew --prefix googletest)" \
  -DZLIB_ROOT="$(brew --prefix zlib)" -DVELES_TEST_OPENGL=ON \
  -DMSGPACK_INCLUDE_PATH="$PWD/build/deps/msgpack-cxx-8.0.0/include" \
  -DPython3_EXECUTABLE="$py"
cmake --build build --parallel 4 --target main_exe run_test render_test
cmake --install build --prefix "$PWD/build/stage"
app="$PWD/build/stage/veles.app"
# Limit deployment to the Cocoa platform, native widgets and icon reader.
for plugin in platforms/libqcocoa.dylib styles/libqmacstyle.dylib imageformats/libqico.dylib; do
  mkdir -p "$app/Contents/PlugIns/${plugin%/*}"
  cp "$qt/plugins/$plugin" "$app/Contents/PlugIns/$plugin"
done
"$qt/bin/macdeployqt" "$app" -no-strip -no-plugins
resources="$app/Contents/Resources"
printf '[Paths]\nPlugins = PlugIns\n' > "$resources/qt.conf"
runtime="$resources/python"
mkdir -p "$runtime/bin" "$runtime/lib"
cp "$py" "$runtime/bin/python3"
cp build/deps/python/install/lib/libpython3.14.dylib "$runtime/lib/"
rsync -a --exclude __pycache__ --exclude '*.a' --exclude 'config-3.14-*' \
  --exclude pip --exclude 'pip-*.dist-info' --exclude '_tkinter.*' \
  build/deps/python/install/lib/python3.14 "$runtime/lib/"
ditto build/deps/python/licenses "$resources/licenses/python"
cp build/deps/msgpack-cxx-8.0.0/LICENSE_1_0.txt "$resources/licenses/msgpack-cxx.txt"
find "$app/Contents/Frameworks" -maxdepth 1 -print
otool -L "$app/Contents/MacOS/veles"
codesign --force --deep --sign - "$app"
ditto -c -k --keepParent "$app" "build/Veles-macOS-$(uname -m).zip"
