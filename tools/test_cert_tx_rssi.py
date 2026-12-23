# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""tools/cert_tx_rssi.py: radiotap parsing, classification and the verdict."""
import importlib.util
import io
import struct
import sys
import unittest
from pathlib import Path

_saved_path = list(sys.path)
spec = importlib.util.spec_from_file_location("cert_tx_rssi", Path(__file__).with_name("cert_tx_rssi.py"))
crs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crs)
sys.path[:] = _saved_path

MAC = bytes.fromhex("020000000001")
OTHER = bytes.fromhex("020000000002")


def radiotap(rate, dbm, fcs=False):
    # present: flags (1), rate (2), channel (3), dBm antsignal (5)
    present = (1 << 1) | (1 << 2) | (1 << 3) | (1 << 5)
    body = bytes([0x10 if fcs else 0, rate]) + struct.pack("<HH", 2412, 0x00a0) + struct.pack("<b", dbm)
    return struct.pack("<BBHI", 0, 0, 8 + len(body), present) + body


def frame(fc0, addr2, length, rate, dbm, fcs=False):
    header = bytes([fc0, 0]) + b"\0\0" + b"\xff" * 6 + addr2 + b"\xff" * 6 + b"\0\0"
    rt = radiotap(rate, dbm, fcs)
    total = len(rt) + length - (0 if fcs else 4)
    return rt + header, total


def pcap(records):
    out = io.BytesIO()
    out.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 127))
    for data, origlen in records:
        out.write(struct.pack("<IIII", 0, 0, len(data), origlen) + data)
    out.seek(0)
    return out


class CertTxRssi(unittest.TestCase):
    def classify(self, data_len):
        data, origlen = data_len
        return crs.classify(data, origlen, MAC, 1107, 1111)

    def test_probe_request_from_the_board_is_reference(self):
        self.assertEqual(self.classify(frame(0x40, MAC, 80, 2, -40)), ("ref", -40))

    def test_probe_request_from_another_device_is_dropped(self):
        self.assertEqual(self.classify(frame(0x40, OTHER, 80, 2, -40)), (None, None))

    def test_burst_length_at_1mbps(self):
        self.assertEqual(self.classify(frame(0x08, OTHER, 1111, 2, -45)), ("burst", -45))
        self.assertEqual(self.classify(frame(0x08, OTHER, 1111, 2, -45, fcs=True)), ("burst", -45))
        data, origlen = frame(0x08, OTHER, 1111, 2, -45)
        rt = len(radiotap(2, -45))
        retry = data[:rt + 1] + bytes([0x08]) + data[rt + 2:]
        self.assertEqual(crs.classify(retry, origlen, MAC, 1107, 1111), ("burst-retry", -45))

    def test_burst_length_at_another_rate_is_dropped(self):
        self.assertEqual(self.classify(frame(0x08, OTHER, 1111, 22, -45)), (None, None))

    def test_other_length_is_dropped(self):
        self.assertEqual(self.classify(frame(0x08, OTHER, 1500, 2, -45)), (None, None))

    def test_stream_and_verdicts(self):
        records = [frame(0x40, MAC, 80, 2, -50)] * 3 + [frame(0x08, OTHER, 1111, 2, -50)] * 10 + \
                  [frame(0x80, OTHER, 200, 2, -30)]
        kept = {"ref": [], "burst": []}
        other = 0
        for data, origlen, _ in crs.frames(pcap(records)):
            kind, level = crs.classify(data, origlen, MAC, 1107, 1111)
            if kind:
                kept[kind].append(level)
            else:
                other += 1
        self.assertEqual((len(kept["ref"]), len(kept["burst"]), other), (3, 10, 1))
        self.assertEqual(crs.summary(kept, other, 1.0)["verdict"], "pass")
        # negative control: a burst 2 dB above the reference fails
        self.assertEqual(crs.summary({"ref": [-50], "burst": [-48]}, 0, 1.0)["verdict"], "over")
        self.assertEqual(crs.summary({"ref": [], "burst": [-48]}, 0, 1.0)["verdict"], "no-data")

    def test_the_loudest_burst_decides(self):
        times = [(0.0, -52), (0.1, -52), (5.0, -48), (5.1, -48)]
        out = crs.summary({"ref": [-50], "burst": [-52, -52, -48, -48]}, 0, 1.0, times)
        self.assertEqual([b["count"] for b in out["bursts"]], [2, 2])
        self.assertEqual((out["burst_median_dbm"], out["verdict"]), (-48, "over"))

    def test_sparse_frames_do_not_merge_into_one_burst(self):
        # 20 matching frames 0.5 s apart (another sender): 20 bursts of one, not one burst of 20
        times = [(i * 0.5, -53) for i in range(20)]
        out = crs.summary({"ref": [-40], "burst": [-53] * 20}, 0, 1.0, times)
        self.assertEqual([b["count"] for b in out["bursts"]], [1] * 20)
        dense = crs.summary({"ref": [-40], "burst": [-53] * 5}, 0, 1.0, [(i * 0.02, -53) for i in range(5)])
        self.assertEqual(dense["bursts"], [{"count": 5, "duration_s": 0.08, "median_dbm": -53}])


if __name__ == "__main__":
    unittest.main()
