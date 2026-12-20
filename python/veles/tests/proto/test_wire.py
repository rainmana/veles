"""Shared protocol-v1 fixtures. Numeric strings preserve precision and -0.0."""
import json
from pathlib import Path
import unittest

from veles.data.bindata import BinData
from veles.proto.msgpackwrap import MsgpackWrapper
from veles.schema.nodeid import NodeID


class WireTest(unittest.TestCase):
    def test_wire_v1(self):
        cases = json.loads(Path(__file__).with_name('wire-v1.json').read_text('utf-8'))
        self.assertTrue(cases)
        for case in cases:
            with self.subTest(case=case):
                decode = {
                    'integer': int,
                    'float64': float,
                    'text': str,
                    'bytes': bytes.fromhex,
                    'node_id': NodeID.from_hex,
                    'bin_data': lambda value: BinData(case['width'], value),
                }
                expected = decode[case['type']](case['value'])
                wire = bytes.fromhex(case['wire'])
                codec = MsgpackWrapper()
                self.assertEqual(codec.packer.pack(expected), wire)
                codec.unpacker.feed(wire)
                actual = codec.unpacker.unpack()
                self.assertIs(type(actual), type(expected))
                self.assertEqual(actual, expected)
                self.assertEqual(codec.packer.pack(actual), wire)
