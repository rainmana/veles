# Copyright 2017 CodiLime
# Modified by Alec Akin (rainmana) for the Veles fork.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import msgpack
import six

from veles.data.bindata import BinData
from veles.compatibility import pep487
from veles.schema import nodeid
from veles.compatibility.int_bytes import int_to_bytes, int_from_bytes
from veles.util.bigint import bigint_encode, bigint_decode


EXT_NODE_ID = 0
EXT_BINDATA = 1
EXT_BIGINT = 2

# Qt 5 reads the whole file into a QByteArray, then sends it as one binary
# value in a transaction. Keep a finite buffer at that signed 32-bit scale.
# Leave the unrelated text and collection limits at msgpack's defaults.
MAX_BINARY_SIZE = (1 << 31) - 1
DEFAULT_BUFFER_SIZE = 100 * 1024 * 1024


class MsgpackWrapper(pep487.NewObject):
    def __init__(self):
        self.packer = msgpack.Packer(
            use_bin_type=True, default=MsgpackWrapper.pack_obj)
        self.unpacker = msgpack.Unpacker(
            raw=False, ext_hook=MsgpackWrapper.load_obj,
            max_buffer_size=MAX_BINARY_SIZE,
            max_str_len=DEFAULT_BUFFER_SIZE,
            max_array_len=DEFAULT_BUFFER_SIZE,
            max_map_len=DEFAULT_BUFFER_SIZE // 2,
            # fields.Any values in protocol v1 and stored SQLite records
            # can contain nested maps with e.g. integer keys.
            strict_map_key=False)

    @classmethod
    def pack_obj(cls, obj):
        if isinstance(obj, nodeid.NodeID):
            return msgpack.ExtType(EXT_NODE_ID, obj.bytes)
        if isinstance(obj, BinData):
            width = int_to_bytes(obj.width, 4, 'little')
            return msgpack.ExtType(EXT_BINDATA, width + obj.raw_data)
        if isinstance(obj, six.integer_types):
            return msgpack.ExtType(EXT_BIGINT, bigint_encode(obj))
        raise TypeError('Object of unknown type {}'.format(obj))

    @classmethod
    def load_obj(cls, code, data):
        if code == EXT_NODE_ID:
            return nodeid.NodeID(data)
        elif code == EXT_BINDATA:
            width = int_from_bytes(data[:4], 'little')
            return BinData.from_raw_data(width, data[4:])
        elif code == EXT_BIGINT:
            return bigint_decode(data)
        return msgpack.ExtType(code, data)
