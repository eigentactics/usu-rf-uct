# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: llm_scan_check_mesh_adv_data (wave57; arity-crossarchive-01 btdm lead).

(data, len): walks the advertising data's AD structures and returns 1 for a mesh packet.
Retail (+0x0..+0x7e): a zero AD length ends the walk (0); so does an AD that starts past len
(bge a1, cursor - data); AD type 0x24 (URI) or 0x29..0x2b (mesh provisioning, message,
beacon) returns 1; a 16-bit service UUID list of length 3 (type 3) whose UUID is 0x1827 or
0x1828 (mesh provisioning/proxy service; (uuid - 0x1827) & 0xffff <= 1) or 0x1859 returns 1;
any other AD is skipped by its length. The generic cases pass a buffer address as len, so the
length bound never ended a walk. Model: the advertising data at bufs[0], len per scenario.
Observation: the return value.
Domain: advertising data up to 31 bytes, as received; len 0..31 including lengths that end
the walk inside or before a mesh AD."""
from btdm_app_fixtures import case_memory

ARENA = 0x400000
DATA = ARENA + 0x2800

FLAGS = bytes([2, 0x01, 0x06])
NAME = bytes([4, 0x09]) + b"abc"


def _uuid(u):
    return bytes([3, 0x03, u & 0xff, u >> 8])


SCENARIOS = [
    (FLAGS + bytes([3, 0x24, 1, 2]), 31),          # URI
    (FLAGS + bytes([2, 0x29, 0]), 31),             # mesh provisioning PDU
    (FLAGS + bytes([2, 0x2a, 0]), 31),             # mesh message
    (FLAGS + bytes([2, 0x2b, 0]), 31),             # mesh beacon
    (FLAGS + bytes([2, 0x2c, 0]), 31),             # just past the mesh types
    (FLAGS + bytes([2, 0x28, 0]), 31),             # just before
    (FLAGS + _uuid(0x1827), 31),
    (FLAGS + _uuid(0x1828), 31),
    (FLAGS + _uuid(0x1826), 31),
    (FLAGS + _uuid(0x1829), 31),
    (FLAGS + _uuid(0x1859), 31),
    (FLAGS + bytes([5, 0x03, 0x27, 0x18, 0x0f, 0x18]), 31),  # UUID list of length 5: not the length-3 form
    (FLAGS + bytes([3, 0x02, 0x27, 0x18]), 31),    # incomplete UUID list (type 2)
    (NAME + bytes([2, 0x2a, 0]), 31),
    (FLAGS + bytes([2, 0x2a, 0]), 3),              # len ends before the mesh AD
    (FLAGS + bytes([2, 0x2a, 0]), 4),              # mesh AD starts at len
    (FLAGS + NAME + _uuid(0x1828), 8),
    (FLAGS + NAME + _uuid(0x1828), 9),
    (bytes([0]), 31),                              # empty
    (FLAGS, 0),
    (FLAGS + NAME, 31),                            # no mesh AD: runs to the trailing zero
]


def cases(base):
    args, mem = base[0]
    for data, length in SCENARIOS:
        arena = bytearray(mem)
        arena[DATA - ARENA:DATA - ARENA + 0x40] = (data + bytes(0x40))[:0x40]
        yield (DATA, length), case_memory(arena)
