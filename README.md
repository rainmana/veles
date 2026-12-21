# Veles

Veles shows the same file as hex, a tree of parsed fields and a plot of how
bytes occur together. A repeating sequence can look like a line in the plot
even when it's hard to spot in the hex editor.

## About this fork

[CodiLime’s CodiSec team and the original contributors](https://github.com/codilime/veles/graphs/contributors)
created Veles. [Upstream](https://github.com/codilime/veles) appears abandoned.
Its [last commit](https://github.com/codilime/veles/commit/e65de5a7c268129acffcdb03034efd8d256d025c)
was on May 18, 2018.

I’m [Alec Akin (@rainmana)](https://github.com/rainmana). With help from
ChatGPT, I [patched Veles](https://github.com/rainmana/veles/pull/1) to run
on Qt 5.15 and modern Python, fixed large file transfers and corrected
visualizations of short files. This is my independent fork. I’ll likely add
features here and may also start a new project with similar tools for
exploring binary data, possibly in Rust.

## Try it

**[Pinned release · v2018.5.0.post1](https://github.com/rainmana/veles/releases/tag/v2018.5.0.post1)**
covers Windows, Linux and macOS. The desktop still shows the original
`2018.05.0.TIF` version in **Help → About**.

| Platform | Download | Getting started |
| --- | --- | --- |
| Windows x64 | [Portable desktop and server](https://github.com/rainmana/veles/releases/download/v2018.5.0.post1/Veles-Windows-x64.zip) | Extract the entire ZIP into a new folder and run `veles.exe`. Qt and Python are included. |
| Ubuntu 24.04 x86-64 | [Desktop and server](https://github.com/rainmana/veles/releases/download/v2018.5.0.post1/Veles-Ubuntu-24.04-x86_64.tar.gz) | [Install the runtime dependencies and launch Veles](BUILDING.md#ubuntu-binary). |
| macOS, Linux and Windows | [Python server and protocol library](https://github.com/rainmana/veles/releases/download/v2018.5.0.post1/Veles-Server.zip) | [Use Python 3.11 or newer](BUILDING.md#server-and-tests). On macOS only the server has been tested. There is no macOS desktop build in this release. |

These builds are unsigned. Check your download against
[SHA256SUMS](https://github.com/rainmana/veles/releases/download/v2018.5.0.post1/SHA256SUMS).
For other Linux distributions, see the [source build instructions](BUILDING.md).

Start with a copy of a familiar file. Open it with **Ctrl+O**, then press
**Ctrl+Shift+V** for the visualization. With that view focused, try **1** for
adjacent byte pairs, **2** for triples and **3** for pairs layered by position.
These views require OpenGL 3.3 core support.

![A tar archive visualized in Veles](resources/screens/tarball.png)

The default profile starts a local TLS server on `127.0.0.1:3135`. Imported
bytes persist in `veles.vdb` after the UI closes. Back up existing profiles
and databases before trying this build. Keep the connection key and
`veles.key` private. Use trusted files while the legacy parsers are under review.

## Credits and license

Veles is copyright 2016–2018 CodiLime. The original code and my patches
are distributed under the [Apache License 2.0](LICENSE-2.0).
See the [attribution notice](python/NOTICE) and [contribution guide](CONTRIBUTING.md).
Bundled libraries retain their own licenses. The [Windows notices](resources/install/windows-libraries.txt)
describe the libraries and where to find their matching sources.
