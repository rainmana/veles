# Veles

Veles lets you explore a binary as hex, a tree of parsed fields and a picture
of how bytes occur together. A repeating sequence can look like a line in
the plot even when it's hard to spot in the hex editor.

![A tar archive visualized in Veles](resources/screens/tarball.png)

This fork restores the [original CodiLime project](https://github.com/codilime/veles)
on current toolchains. It keeps the C++/Qt desktop and Python/SQLite server
as a reference for a future Rust implementation.

## Try it

- **Windows x64** — Sign in to GitHub and open a trusted, successful
  [Build and test run](https://github.com/rainmana/veles/actions/workflows/build.yml).
  Under **Artifacts** download **Veles-Windows-x64**, extract the entire
  archive to a new folder and run `veles.exe`. These unsigned development
  builds expire after 14 days. Qt and Python travel with the executable.
- **Linux** — Follow the [build and test instructions](BUILDING.md).
- **macOS** — CI covers the Python server. The desktop needs separate testing.

Start with a copy of a familiar file. Open it with **Ctrl+O**, then press
**Ctrl+Shift+V** for the visualization. With that view focused, try **1** for
adjacent byte pairs, **2** for triples and **3** for pairs layered by position.
These views require OpenGL 3.3 core support.

The default profile starts a local TLS server on `127.0.0.1:3135`. Imported
bytes persist in `veles.vdb` after the UI closes. Back up existing profiles
and databases before trying this branch. Keep the connection key and
`veles.key` private. Use trusted files while the legacy parsers are under review.

[Build instructions and troubleshooting](BUILDING.md) ·
[Original project page](https://codisec.com/veles/) ·
[Apache 2.0 license](LICENSE-2.0)
