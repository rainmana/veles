# Build and test Veles

These instructions cover [rainmana’s patched fork](README.md).
Run these commands at the repository root. The desktop needs CMake 3.22+,
a C++17 compiler, Qt 5.15 (Widgets and Network with TLS), zlib 1.2.13+,
MessagePack C++ headers and Python 3.11+. The Python interpreter generates
the C++ protocol types at build time and runs the local server at launch.
Keep the virtual environment active for both steps.

## Ubuntu binary

For the [pinned x86-64 build](README.md#try-it), run these commands from the
download folder on Ubuntu 24.04. Keep the extracted directory together.

```sh
sudo apt-get update
sudo apt-get install python3-venv libqt5widgets5t64 libqt5network5t64 libgl1 libgl1-mesa-dri
tar -xzf Veles-Ubuntu-24.04-x86_64.tar.gz
cd Veles-Ubuntu-24.04-x86_64
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r share/veles-server/requirements.txt
./bin/veles
```

For later launches, activate the same virtual environment or set
`VELES_PYTHON` to its absolute Python path.

## Ubuntu 24.04

```sh
sudo apt-get update
sudo apt-get install ca-certificates cmake g++ ninja-build qtbase5-dev \
  libmsgpack-cxx-dev zlib1g-dev libgtest-dev libgmock-dev python3-venv \
  xvfb xauth libgl1-mesa-dri libglx-mesa0 fonts-dejavu-core

python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r python/requirements.txt
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DPython3_EXECUTABLE="$VIRTUAL_ENV/bin/python" -DVELES_TEST_OPENGL=ON
cmake --build build --parallel 2
xvfb-run -a ctest --test-dir build --output-on-failure
./build/veles
```

Give the executable a filename to open it at startup. To install under a
user-owned prefix, run `cmake --install build --prefix "$HOME/.local"`.
Keep the Python environment available. To run outside the activated shell,
set `VELES_PYTHON` to the absolute path of its Python executable.

To repeat the entire Linux CI build, including importing a synthetic file
into a fresh database with the installed GUI, run the following in a clean
checkout with Docker.

```sh
docker build -f test/build/Dockerfile .
```

## Windows x64

For the prebuilt archive, see [Try it](README.md#try-it). The following
source build uses the MSYS2 UCRT64 shell and a separate x64 CPython 3.14
installation from python.org. Adjust the path in the first line.

```bash
py="/c/Users/YOUR_NAME/AppData/Local/Programs/Python/Python314/python.exe"
pacman -S --needed mingw-w64-ucrt-x86_64-{gcc,cmake,ninja,qt5-base,msgpack-cxx,zlib}
"$py" -m venv .venv
py="$PWD/.venv/Scripts/python.exe"
"$py" -m pip install -r python/requirements.txt
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DBUILD_TESTING=OFF \
  -DPython3_EXECUTABLE="$(cygpath -m "$py")"
cmake --build build --parallel 4
"$py" test/build/package_windows.py "build/Veles UI" "$(cygpath -m /ucrt64)"
./build/portable/veles.exe
```

Packaging needs internet access to download the checksum-verified CPython
embeddable distribution and binary wheels. It expects a fresh
`build/portable` directory name. Move any earlier output aside first.
The [workflow](.github/workflows/build.yml) runs an import test on a clean
Windows runner with the build tools removed from the application search path.

## macOS

### Run the prebuilt app

1. In **Apple menu → About This Mac**, look for **Chip** (Apple silicon) or
   **Processor** (Intel). Download the matching [ZIP](README.md#try-it).
   Both builds were tested on macOS 15.8.3.
2. In Terminal, run `cd ~/Downloads`, then `shasum -a 256 Veles-macOS-*.zip`.
   Compare the result with [SHA256SUMS](https://github.com/rainmana/veles/releases/download/v2018.5.0.post1/SHA256SUMS).
3. Double-click the ZIP, move `veles.app` to Applications and open it.
   Qt and Python are bundled. No Homebrew or separate Python installation
   is required.

The app is ad hoc signed and has no Apple Developer ID or notarization.
If Gatekeeper blocks it, verify the download and follow
[Apple’s instructions for opening an app from an unidentified developer](https://support.apple.com/en-us/102445)
only if you trust the source. Keep system security protections enabled.

Veles stores the default database and TLS identity under
`~/Library/Application Support/CodiSec/Veles`. Back up that folder before
upgrading. An existing profile or `VELES_PYTHON` override can select an
external server or interpreter.

### Build and test locally

The Mac packages were added after the pinned release. Use the
[macOS build source](https://github.com/rainmana/veles/tree/5343aa22ad27af910fe34d90eae4e21a88d87d3e)
for these commands. Install Xcode Command Line Tools and Homebrew first.
Intel builds also need Rust and OpenSSL 3 because the current Python
`cryptography` package only provides prebuilt Mac wheels for Apple silicon.
Homebrew has ended Intel support. The [Intel CI steps](.github/workflows/macos.yml)
use the libraries on the macOS 15 runner and build MD4C from source.

From the root of a clean checkout with no existing `build` directory, run

```sh
brew install cmake ninja qt@5 googletest zlib zstd
if [ "$(uname -m)" = x86_64 ]; then
  brew install rust openssl@3
fi
bash test/build/package_macos.sh
ctest --test-dir build --output-on-failure
open build/stage/veles.app
```

The script downloads checksum-verified CPython, MessagePack C++ headers
and the Qt Base sources for license notices. It builds for the current CPU
and creates an ad hoc signed ZIP in `build/`. The
[macOS workflow](.github/workflows/macos.yml) also tests the extracted app
on fresh GitHub-hosted runners so the file import cannot affect your profile.

## Server and tests

On Windows, macOS or Linux, select a Python 3.11+ virtual environment.
These instructions cover [rainmana’s patched fork](README.md).
If you downloaded [Veles-Server.zip](README.md#try-it), extract it, enter
the `Veles-Server` directory and run `python -m pip install .` followed by
`python srv.py --help` to see the connection and database options.
Run `python -m unittest discover` there to check your installation.

From a full source checkout, run these commands at the repository root.

```sh
python -m pip install ./python
cd python
python -m unittest discover
```

The integration tests use temporary directories and ephemeral loopback ports.
For a standalone server the startup URL contains `REDACTED`. Supply the
original key privately when connecting. The desktop handles this automatically.
The C++ unit tests require GoogleTest and GoogleMock. Without them, CMake
omits the C++ tests. The optional OpenGL tests also need a display, which
can be a virtual display with Mesa software rendering.

## Compatibility reference

The Python and C++ suites share [protocol v1 examples](python/veles/tests/proto/wire-v1.json).
Each `wire` field is one complete MessagePack value in hex. Numbers are
decimal strings to preserve signed zero and integers larger than 64 bits.
Bytes and 24-byte node IDs are hex. Binary data elements are unsigned integers
with a bit width. Python checks the decoded types and values. Both runtimes
check the precise encoded bytes. A future Rust codec can reuse the same file.

The server tests also check that a TLS identity survives a restart, a wrong
certificate pin fails and reads span the 64 KiB binary data pages in schema
version 2. Use these as initial compatibility checks before porting the UI.

Desktop CI imports 100 MiB plus a partial page over TLS. The legacy client
still sends a whole file in one transaction, so allow for several in-memory
copies. The Python decoder caps buffered data at 2 GiB minus one byte.
Actual file limits also depend on Qt, message overhead and available memory.
Keep the service on trusted loopback connections. Protocol v1 allows maps
with non-string keys in arbitrary metadata.

## Troubleshooting

- **Server won't start** — Check the log, the selected interpreter and port
  3135. A saved connection profile can still point at a previous installation.
  For a build-tree launch, use the `python/srv.py` beside the executable.
  A Linux install uses `share/veles-server/srv.py` under its prefix.
- **Local data** — The default locations are
  `%LOCALAPPDATA%\CodiSec\Veles` on Windows and
  `$XDG_DATA_HOME/CodiSec/Veles` on Linux (normally
  `~/.local/share/CodiSec/Veles`). Close Veles before copying a database.
  If one half of the TLS identity is missing, restore the matching
  `veles.cert` and `veles.key` together.
- **Empty visualization** — Check for OpenGL 3.3 core support. A digram
  requires at least two bytes and a trigram requires at least three.
  On Linux, try `LIBGL_ALWAYS_SOFTWARE=1 ./build/veles` to compare drivers.
