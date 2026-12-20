"""Exercise the same readiness line, wire format and shutdown as the desktop."""
import asyncio
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from veles.async_client.conn import AsyncRemoteConnection
from veles.async_client.proto import create_client
from veles.schema.nodeid import NodeID
from veles.scli.client import SslClient
from veles.util.helpers import parse_url


class ServerTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.loop = asyncio.get_running_loop()

    async def start(self, scheme):
        proc = await asyncio.create_subprocess_exec(
            sys.executable, '-u', str(Path(__file__).resolve().parents[2] / 'srv.py'),
            '--cert-dir', str(self.root / 'identity'),
            '-', str(self.root / 'test.vdb'), stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        key = '0123456789abcdef0123456789abcdef'
        proc.stdin.write(f'{scheme}://{key}@127.0.0.1:0\n'.encode())
        await proc.stdin.drain()
        proc.stdin.close()

        async def stop():
            if proc.returncode is None:
                proc.kill()
            await proc.wait()

        self.addAsyncCleanup(stop)
        output = []
        while True:
            line = await asyncio.wait_for(proc.stdout.readline(), 10)
            if not line:
                self.fail(b''.join(output).decode(errors='replace'))
            self.assertNotIn(key.encode(), line)
            if b'Client url: ' in line:
                url = line.split(b'Client url: ', 1)[1].decode().strip()
                self.assertEqual(parse_url(url).auth_key, 'REDACTED')
                url = url.replace('REDACTED', key, 1)
                self.assertGreater(parse_url(url).port, 0)
                return proc, url
            output.append(line)

    async def connect(self, url):
        transport, proto = await asyncio.wait_for(create_client(self.loop, url), 5)
        self.addCleanup(transport.close)
        return transport, AsyncRemoteConnection(self.loop, proto)

    async def test_tcp_binary_data(self):
        _, url = await self.start('veles')
        transport, conn = await self.connect(url)
        data = bytes(range(256)) * 257
        metadata = {'nested': {1: 'value', '1': b'bytes'}}
        node, created = conn.create(parent=NodeID.root_id, bindata={'data': data},
                                    data={'metadata': metadata})
        await asyncio.wait_for(created, 5)
        self.assertEqual(await asyncio.wait_for(node.get_data('metadata'), 5), metadata)
        self.assertEqual(await asyncio.wait_for(
            node.get_bindata('data', 253, 65539), 5), data[253:65539])
        transport.close()

    async def test_tls_restart(self):
        proc, url = await self.start('veles+ssl')
        address = parse_url(url)

        def upload():
            client = SslClient(address.host, address.port, address.auth_key,
                               address.fingerprint, quit_on_close=True)
            with client.sock:
                return client.create(NodeID.root_id, data={'label': 'Δ'},
                                     bindata={'data': b'\x00\xff'})

        node_id = await asyncio.wait_for(asyncio.to_thread(upload), 10)
        self.assertEqual(await asyncio.wait_for(proc.wait(), 5), 0)
        _, second = await self.start('veles+ssl')
        self.assertEqual(parse_url(second).fingerprint, address.fingerprint)
        transport, conn = await self.connect(second)
        self.assertEqual(await asyncio.wait_for(
            conn.get_data(node_id, 'label'), 5), 'Δ')
        self.assertEqual(await asyncio.wait_for(
            conn.get_bindata(node_id, 'data', 0, None), 5), b'\x00\xff')
        transport.close()

    async def test_wrong_tls_pin(self):
        _, url = await self.start('veles+ssl')
        incorrect = url.replace(parse_url(url).fingerprint, '0' * 64)
        with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
            await asyncio.wait_for(create_client(self.loop, incorrect), 5)
