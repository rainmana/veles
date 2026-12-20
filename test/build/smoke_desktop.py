"""Open a file through the Linux GUI, then check the bytes in its new database."""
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
        # Cross a SQLite page boundary, including every possible byte.
        content = bytes(range(256)) * 257
        sample.write_bytes(content)
        env = dict(os.environ, XDG_CONFIG_HOME=folder, XDG_DATA_HOME=folder,
                   XDG_CACHE_HOME=folder, VELES_PYTHON=sys.executable)
        proc = subprocess.Popen([executable, sample], env=env,
                                start_new_session=True, cwd=root)
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f'Veles exited early ({proc.returncode})')
                for path in root.rglob('veles.vdb'):
                    db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
                    try:
                        pages = db.execute(
                            "SELECT data FROM node_bindata WHERE name='data' "
                            "ORDER BY page").fetchall()
                    except sqlite3.OperationalError:
                        continue  # SQLite may still be creating the schema.
                    finally:
                        db.close()
                    if pages:
                        assert b''.join(row[0] for row in pages) == content
                        assert (path.parent / 'veles.cert').is_file()
                        time.sleep(1)
                        if proc.poll() is not None:
                            raise RuntimeError('Veles exited after importing')
                        print(f'Veles imported {len(content)} bytes over local TLS')
                        return
                time.sleep(0.2)
            raise TimeoutError('No file data reached the Veles database')
        finally:
            # Clean up the test's private process group, including srv.py.
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            proc.wait(timeout=5)


if __name__ == '__main__':
    smoke_test(Path(sys.argv[1]).resolve(strict=True))
