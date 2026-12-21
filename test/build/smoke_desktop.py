"""Open a file through the GUI, then check the bytes in its new database."""
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time


def smoke_test(executable):
    with tempfile.TemporaryDirectory(prefix='veles desktop ') as folder:
        root = Path(folder)
        sample = root / 'sample data.bin'
        # A single desktop transaction must cross msgpack's default 100 MiB
        # limit. Include a final partial 64 KiB page and check it separately.
        page_size = 64 * 1024
        full_pages = 100 * 1024 * 1024 // page_size
        pattern = bytes(range(256)) * 256

        def page(index):
            return index.to_bytes(4, 'little') + pattern[4:]

        tail = b'Veles end of file'
        with sample.open('wb') as output:
            for index in range(full_pages):
                output.write(page(index))
            output.write(tail)
        env = dict(os.environ, XDG_CONFIG_HOME=folder, XDG_DATA_HOME=folder,
                   XDG_CACHE_HOME=folder, VELES_PYTHON=sys.executable,
                   VELES_LOG_TO_STDERR='1')
        windows = sys.platform == 'win32'
        data_dir = root
        if sys.platform == 'darwin':
            data_dir = Path.home() / 'Library/Application Support/CodiSec/Veles'
            if env.get('RUNNER_ENVIRONMENT') != 'github-hosted' or data_dir.exists():
                raise RuntimeError('macOS smoke test requires a fresh hosted runner')
            for name in ('VELES_PYTHON', 'QT_PLUGIN_PATH', 'PYTHONHOME', 'PYTHONPATH',
                         'DYLD_FRAMEWORK_PATH', 'DYLD_LIBRARY_PATH'):
                env.pop(name, None)
            env['PATH'] = '/usr/bin:/bin:/usr/sbin:/sbin'
        if windows:
            # Qt uses native settings and AppLocalDataLocation on Windows.
            data_dir = Path(env['LOCALAPPDATA']) / 'CodiSec' / 'Veles'
            if env.get('RUNNER_ENVIRONMENT') != 'github-hosted' or data_dir.exists():
                raise RuntimeError('Windows smoke test requires a fresh hosted runner')
            env.pop('VELES_PYTHON')
            env.pop('QT_PLUGIN_PATH', None)
            env['PATH'] = str(Path(env['SYSTEMROOT']) / 'System32')
            env['QT_LOGGING_TO_CONSOLE'] = '1'
            # Verify that the bundled interpreter can import the staged code
            # and its native extensions without any system Python on PATH.
            subprocess.run([executable.parent / 'runtime/python.exe', '-c',
                            'import sqlite3, ssl, msgpack, veles.server.proto; '
                            'from cryptography import x509; print(ssl.OPENSSL_VERSION)'],
                           env=env, cwd=root, check=True, timeout=15)
        proc = subprocess.Popen([executable, sample], env=env, stdin=subprocess.DEVNULL,
                                start_new_session=not windows, cwd=root)
        try:
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f'Veles exited early ({proc.returncode})')
                for path in data_dir.rglob('veles.vdb'):
                    db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
                    try:
                        pages = db.execute(
                            "SELECT page, data FROM node_bindata WHERE name='data' "
                            "ORDER BY page")
                        count = 0
                        for index, data in pages:
                            expected = page(index) if index < full_pages else tail
                            if index != count or data != expected:
                                raise AssertionError(f'Unexpected content at page {index}')
                            count += 1
                    except sqlite3.OperationalError:
                        continue  # SQLite may still be creating the schema.
                    finally:
                        db.close()
                    if count:
                        if count != full_pages + 1:
                            raise AssertionError(f'Incomplete import of {count} pages')
                        if not (path.parent / 'veles.cert').is_file():
                            raise AssertionError('Missing local TLS certificate')
                        time.sleep(1)
                        if proc.poll() is not None:
                            raise RuntimeError('Veles exited after importing')
                        print(f'Veles imported {sample.stat().st_size} bytes over local TLS')
                        return
                time.sleep(0.2)
            files = [p.name for p in data_dir.rglob('veles.*')]
            raise TimeoutError(f'No file data reached the Veles database. Found {files}')
        finally:
            if windows:
                if proc.poll() is None:
                    subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'])
            else:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            proc.wait(timeout=5)


if __name__ == '__main__':
    smoke_test(Path(sys.argv[1]).resolve(strict=True))
