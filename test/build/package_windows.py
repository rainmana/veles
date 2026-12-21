"""Assemble an x64 MSYS2 UCRT build with its own CPython runtime."""
import hashlib
import io
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.request import urlopen
from zipfile import ZipFile

PYTHON = '3.14.11'
EMBED_SHA256 = '52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'


def package(build, prefix):
    if sys.version_info[:2] != (3, 14) or sys.platform != 'win32':
        raise RuntimeError('Packaging requires Windows CPython 3.14 x64')
    dest = build.parent / 'portable'
    dest.mkdir()
    shutil.copytree(build / 'python', dest / 'python')
    shutil.copy2('LICENSE-2.0', dest)
    shutil.copy2('python/NOTICE', dest)
    shutil.copy2('resources/install/windows-libraries.txt', dest)
    shutil.copytree(prefix / 'share/licenses', dest / 'licenses/msys2')
    shutil.copy2('resources/install/icu-LICENSE.txt', dest / 'licenses')
    (dest / 'qt.conf').write_text('[Paths]\nPrefix=.\nPlugins=.\n')
    # Qt loads the platform, image codecs and TLS provider at runtime.
    plugins = prefix / 'share/qt5/plugins'
    binaries = prefix / 'bin'
    pending = [build / 'veles.exe', *binaries.glob('libssl-*.dll'),
               *binaries.glob('libcrypto-*.dll')]
    for plugin in ['platforms/qwindows.dll', 'imageformats/qico.dll']:
        pending.append(plugins / plugin)
    # Follow PE imports within this toolchain only. Never ship system DLLs.
    while pending:
        source = pending.pop()
        relative = source.relative_to(plugins) if source.is_relative_to(plugins) else source.name
        target = dest / relative
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        imports = subprocess.check_output(
            [binaries / 'objdump.exe', '-p', source], text=True, errors='replace')
        for name in re.findall(r'DLL Name:\s+(\S+)', imports):
            if (binaries / name).is_file():
                pending.append(binaries / name)

    runtime = dest / 'runtime'
    url = f'https://www.python.org/ftp/python/{PYTHON}/python-{PYTHON}-embed-amd64.zip'
    with urlopen(url, timeout=60) as response:
        archive = response.read()
    if hashlib.sha256(archive).hexdigest() != EMBED_SHA256:
        raise RuntimeError('Unexpected Python archive checksum')
    with ZipFile(io.BytesIO(archive)) as z:
        z.extractall(runtime)
    with (runtime / 'python314._pth').open('a') as paths:
        paths.write('\n../python\n')
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--only-binary=:all:',
                    '--no-compile', '--target', runtime, '-r', 'python/requirements.txt'],
                   check=True)


if __name__ == '__main__':
    package(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
