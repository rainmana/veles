#!/bin/bash
# Build from the repository root in a fresh checkout on macOS.
set -euo pipefail
case "$(uname -m)" in
  arm64)
    arch=aarch64
    digest=31560ea435133f1f81691492e56a84471e618ce242a835eb87e24c79c57c993c ;;
  x86_64)
    arch=x86_64
    digest=9e108fdb39f20ebcd1e618c3ece8d34e9b98731429e5f81729c867e94604b191 ;;
  *) exit 1 ;;
esac
mkdir -p build/deps
cd build/deps
curl -fsSL --retry 3 -o python.tar.gz \
  "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.14.11%2B20261215-$arch-apple-darwin-install_only_stripped.tar.gz"
echo "$digest  python.tar.gz" | shasum -a 256 -c -
tar -xzf python.tar.gz
curl -fsSL --retry 3 -o msgpack.tar.gz \
  https://github.com/msgpack/msgpack-c/releases/download/cpp-8.0.0/msgpack-cxx-8.0.0.tar.gz
echo '4a3c0c0ac55ef4456c2d0b93c21b5d105aa3a8f21ef8fa9758550feaf989b92f  msgpack.tar.gz' | shasum -a 256 -c -
tar -xzf msgpack.tar.gz
cd ../..
py="$PWD/build/deps/python/bin/python3"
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
"$qt/bin/macdeployqt" "$app" -no-strip -no-codesign
resources="$app/Contents/Resources"
ditto build/deps/python "$resources/python"
find "$app/Contents/Frameworks" -maxdepth 1 -print
codesign --force --deep --sign - "$app"
ditto -c -k --keepParent "$app" "build/Veles-macOS-$(uname -m).zip"
