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
curl -fsSL --retry 3 -o qtbase.tar.xz \
  https://download.qt.io/archive/qt/5.15/5.15.19/submodules/qtbase-everywhere-opensource-src-5.15.19.tar.xz
echo '51e91c73abacab81e64efd01bf95794e79c0e605ad80947a024769f0dd620a32  qtbase.tar.xz' | shasum -a 256 -c -
curl -fsSL --retry 3 -o hardcoded-paths.diff \
  https://raw.githubusercontent.com/Homebrew/homebrew-core/1cf441a09f572566b1b7c4695a4d169d1177248a/Patches/glib/hardcoded-paths.diff
echo 'd846efd0bf62918350da94f850db33b0f8727fece9bfaf8164566e3094e80c97  hardcoded-paths.diff' | shasum -a 256 -c -
cd ../..
py="$PWD/build/deps/python/install/bin/python3"
# Current cryptography releases no longer publish Intel Mac wheels.
# Link the Intel extension statically so the app does not depend on Homebrew.
if [[ $arch == x86_64 ]]; then
  OPENSSL_DIR="$(brew --prefix openssl@3)" OPENSSL_STATIC=1 \
    "$py" -m pip install --no-compile --no-binary=cryptography 'cryptography==51.0.1'
fi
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
  install_name_tool -id "@executable_path/../PlugIns/$plugin" "$app/Contents/PlugIns/$plugin"
done
"$qt/bin/macdeployqt" "$app" -no-strip -no-plugins
# macdeployqt misses the Brotli decoder's private @rpath dependency.
frameworks="$app/Contents/Frameworks"
if [[ -f "$frameworks/libbrotlidec.1.dylib" && ! -f "$frameworks/libbrotlicommon.1.dylib" ]]; then
  cp "$(brew --prefix brotli)/lib/libbrotlicommon.1.dylib" "$frameworks/"
  install_name_tool -id @loader_path/libbrotlicommon.1.dylib "$frameworks/libbrotlicommon.1.dylib"
  install_name_tool -change @rpath/libbrotlicommon.1.dylib @loader_path/libbrotlicommon.1.dylib \
    "$frameworks/libbrotlidec.1.dylib"
fi
# The Intel Qt bottle links MD4C by its Homebrew path. A locally built
# MD4C uses an @rpath ID, so macdeployqt copies it but can miss that link.
if [[ $arch == x86_64 ]]; then
  md4c=libmd4c.0.dylib
  install_name_tool -id "@executable_path/../Frameworks/$md4c" "$frameworks/$md4c"
  for module in "$frameworks"/Qt*.framework; do
    name="$(basename "$module" .framework)"
    install_name_tool -change "/usr/local/opt/md4c/lib/$md4c" \
      "@executable_path/../Frameworks/$md4c" "$module/Versions/5/$name"
  done
fi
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
"$py" test/build/macos_notices.py "$resources" "$(brew --prefix)" build/deps/qtbase.tar.xz
cp build/deps/hardcoded-paths.diff "$resources/licenses/homebrew/glib/"
find "$app/Contents/Frameworks" -maxdepth 1 -print
# Reject accidental references to build-machine libraries.
find "$app/Contents" -type f \( -name '*.dylib' -o -name '*.so' -o -path '*/Versions/5/Qt*' \
    -o -name veles -o -name python3 \) -print0 | xargs -0 otool -L > build/linkage.txt
if grep -E '^[[:space:]]+/(opt/|usr/local/|Users/|private/)' build/linkage.txt; then
  echo "Dependency outside the app and macOS SDK" >&2
  exit 1
fi
codesign --force --deep --sign - "$app"
ditto -c -k --keepParent "$app" "build/Veles-macOS-$(uname -m).zip"
