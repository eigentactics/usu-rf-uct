# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""coap_ab.py: the stdlib CoAP codec against RFC 7252/7959 encodings, the RFC 7252 4.8
retransmission check, the Observe analysis, and the client tests against a local fake node."""
import argparse
import importlib.util
from pathlib import Path
import socket
import sys
import threading
import time
import unittest
import zlib


def load():
    path = Path(__file__).resolve().parent / "app-ab" / "coap_ab.py"
    spec = importlib.util.spec_from_file_location("coap_ab_under_test", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


coap = load()
M = coap.Message


class Codec(unittest.TestCase):
    def test_rfc7252_appendix_a_get_temperature(self):
        # RFC 7252 A.1 / Figure 16: CON GET /temperature, MID 0x7d34, no token, and its
        # piggybacked 2.05 "22.3 C".
        req = M(coap.CON, coap.GET, 0x7D34, b"", [(coap.URI_PATH, b"temperature")])
        raw = bytes([0x40, 0x01, 0x7D, 0x34, 0xBB]) + b"temperature"
        self.assertEqual(coap.encode(req), raw)
        back = coap.decode(raw)
        self.assertEqual((back.type, back.code, back.mid, back.token, back.path), (coap.CON, 1, 0x7D34, b"", "/temperature"))
        rsp = bytes([0x60, 0x45, 0x7D, 0x34, 0xFF]) + b"22.3 C"
        back = coap.decode(rsp)
        self.assertEqual((back.type, coap.code_str(back.code), back.mid, back.payload), (coap.ACK, "2.05", 0x7D34, b"22.3 C"))
        self.assertEqual(coap.encode(back), rsp)

    def test_header_with_token_and_empty_messages(self):
        # 3.1: Ver=1, T, TKL; a CoAP ping is an empty CON and the reply an RST with the same MID.
        msg = M(coap.NON, coap.CONTENT, 0x1234, b"\x01\x02\x03\x04")
        self.assertEqual(coap.encode(msg), bytes([0x54, 0x45, 0x12, 0x34, 1, 2, 3, 4]))
        self.assertEqual(coap.encode(M(coap.CON, 0, 0xBEEF)), bytes([0x40, 0, 0xBE, 0xEF]))
        self.assertEqual(coap.encode(M(coap.RST, 0, 0xBEEF)), bytes([0x70, 0, 0xBE, 0xEF]))
        self.assertEqual(coap.code_str(coap.CONTINUE), "2.31")
        self.assertEqual(coap.code_str(coap.TOO_LARGE), "4.13")

    def test_option_delta_and_length_extensions(self):
        # 3.1: nibble 13 = 8-bit extension (value - 13), 14 = 16-bit extension (value - 269).
        msg = M(coap.CON, coap.PUT, 1, b"", [(coap.SIZE1, b"\x04\x00"), (coap.URI_PATH, b"up")])
        raw = coap.encode(msg)
        # Uri-Path (11) first: delta 11 len 2; then Size1 (60): delta 49 -> 13 + 36
        self.assertEqual(raw[4:], bytes([0xB2]) + b"up" + bytes([0xD2, 36, 0x04, 0x00]))
        big = M(coap.CON, coap.GET, 1, b"", [(2049, b"x" * 300)])
        raw = coap.encode(big)
        self.assertEqual(raw[4:9], bytes([0xEE, (2049 - 269) >> 8, (2049 - 269) & 0xFF, (300 - 269) >> 8, (300 - 269) & 0xFF]))
        self.assertEqual(coap.decode(raw).options, [(2049, b"x" * 300)])
        self.assertEqual(coap.decode(coap.encode(msg)).options, [(coap.URI_PATH, b"up"), (coap.SIZE1, b"\x04\x00")])

    def test_repeated_options_keep_order_and_zero_delta(self):
        msg = M(coap.CON, coap.GET, 7, b"t", coap.path_options("/a/b?x=1&y=2"))
        raw = coap.encode(msg)
        self.assertEqual(raw[5:], bytes([0xB1]) + b"a" + bytes([0x01]) + b"b" + bytes([0x43]) + b"x=1" + bytes([0x03]) + b"y=2")
        back = coap.decode(raw)
        self.assertEqual((back.path, back.query), ("/a/b", {"x": "1", "y": "2"}))

    def test_uint_and_block_values(self):
        # 3.2: minimal-length uint, 0 is the empty string. RFC 7959 2.2: NUM | M | SZX.
        self.assertEqual(coap.encode_uint(0), b"")
        self.assertEqual(coap.encode_uint(255), b"\xff")
        self.assertEqual(coap.encode_uint(256), b"\x01\x00")
        self.assertEqual(coap.encode_block(0, False, 0), b"")
        self.assertEqual(coap.encode_block(0, True, 6), b"\x0e")
        self.assertEqual(coap.encode_block(1, True, 6), b"\x1e")
        self.assertEqual(coap.encode_block(20, False, 2), b"\x01\x42")
        self.assertEqual(coap.encode_block(4095, True, 6), b"\xff\xfe")
        self.assertEqual(coap.decode_block(b"\x01\x42"), (20, False, 2))
        self.assertEqual(coap.decode_block(b""), (0, False, 0))
        with self.assertRaises(coap.CoapError):
            coap.encode_block(0, False, 7)

    def test_format_errors(self):
        for raw in (b"\x40\x01\x00", bytes([0x49, 1, 0, 0]) + b"123456789", bytes([0x40, 1, 0, 0, 0xFF]),
                    bytes([0x40, 1, 0, 0, 0xF0]), bytes([0x40, 1, 0, 0, 0x0D]), bytes([0x40, 0, 0, 0, 0xFF, 1]),
                    bytes([0x00, 1, 0, 0]), bytes([0x40, 1, 0, 0, 0x14, 1])):
            with self.assertRaises(coap.CoapError, msg=raw.hex()):
                coap.decode(raw)

    def test_link_format_and_payload_checks(self):
        links = coap.parse_link_format('</sensor>;rt="c3ab.sensor";if="core.s";obs;ct=0,</blob>;sz=131072;ct=42')
        self.assertEqual(links, {"/sensor": {"rt": "c3ab.sensor", "if": "core.s", "obs": True, "ct": "0"},
                                 "/blob": {"sz": "131072", "ct": "42"}})
        body = "seq=5 uptime_ms=1000 value=3"
        good = f"{body} crc={zlib.crc32(body.encode()):08x}".encode()
        self.assertEqual(coap.sensor_check(good)["seq"], 5)
        self.assertIsNone(coap.sensor_check(good.replace(b"seq=5", b"seq=6")))
        self.assertEqual(coap.blob_bytes(4, 255), bytes([(255 * 31) & 0xFF, (256 * 31 ^ 1) & 0xFF, (257 * 31 ^ 1) & 0xFF,
                                                         (258 * 31 ^ 1) & 0xFF]))


def opts(**kw):
    base = dict(rtx_tolerance_s=0.15, rtx_tolerance_rel=0.02)
    base.update(kw)
    return argparse.Namespace(**base)


class Backoff(unittest.TestCase):
    def test_rfc_backoff_passes(self):
        for t0 in (2.0, 2.5, 2.99):
            arrivals = [0, t0, 3 * t0, 7 * t0, 15 * t0]
            self.assertTrue(coap.check_backoff(arrivals, 4, opts())["ok"], t0)
        self.assertTrue(coap.check_backoff([0], 0, opts())["ok"])
        # give-up: withheld 5 times, still exactly 1 + MAX_RETRANSMIT transmissions
        self.assertTrue(coap.check_backoff([0, 2.2, 6.6, 15.4, 33.0], 5, opts())["ok"])
        # k6b client-ab1 r1-retail MID 10386: the board's timer fired at 2.031 and 6.082 s, the
        # first retransmission reached the host 86 ms late; interval ratios alone said 1.87.
        self.assertTrue(coap.check_backoff([0, 2.117, 6.079], 2, opts())["ok"])

    def test_mutations_fail(self):
        # no doubling (a constant timeout), a too-short first timeout, an unrandomized but too
        # long one, a missing retransmission, a retransmission after the ACK
        self.assertFalse(coap.check_backoff([0, 2.4, 4.8, 7.2], 3, opts())["ok"])
        self.assertFalse(coap.check_backoff([0, 1.0, 3.0], 2, opts())["ok"])
        self.assertFalse(coap.check_backoff([0, 3.5, 10.5], 2, opts())["ok"])
        self.assertFalse(coap.check_backoff([0, 2.4], 2, opts())["ok"])
        self.assertFalse(coap.check_backoff([0, 2.4, 7.2], 1, opts())["ok"])
        self.assertFalse(coap.check_backoff([0, 2.0, 6.0, 14.0, 30.0, 62.0], 5, opts())["ok"])

    def test_board_timer_lines(self):
        good = [{"n": "1", "next_timeout_ms": "4800"}, {"n": "4", "next_timeout_ms": "38400"}]
        self.assertTrue(coap.check_board_timeouts(good)["ok"])
        self.assertFalse(coap.check_board_timeouts([{"n": "2", "next_timeout_ms": "4800"}])["ok"])

    def test_schedule(self):
        period, positions = coap.parse_schedule("40:7=1,19=2,31=3")
        self.assertEqual((period, positions), (40, {7: 1, 19: 2, 31: 3}))


class Observe(unittest.TestCase):
    def test_gaps_duplicates_reorders(self):
        notes = []
        for i, seq in enumerate([1, 2, 3, 5, 4, 6, 6, 8]):
            notes.append((10 + 0.5 * i, seq, 1000 + 500 * seq, 100 + i, coap.NON))
        r = coap.analyze_observe(notes, 0.5)
        self.assertEqual((r["expected"], r["unique"], r["gaps"], r["duplicates"], r["reorders"]), (8, 7, 1, 1, 1))
        self.assertEqual(r["mid_duplicates"], 0)
        steady = [(i * 0.5, i, i * 500, i, coap.NON) for i in range(20)]
        r = coap.analyze_observe(steady, 0.5)
        self.assertEqual((r["gaps"], r["duplicates"], r["reorders"], r["jitter_ms"]["max"]), (0, 0, 0, 0.0))


class FakeNode(threading.Thread):
    """The board's resources in Python, for the host client tests (no retransmissions)."""

    def __init__(self):
        super().__init__(daemon=True)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.1)
        self.addr = self.sock.getsockname()
        self.stop = threading.Event()
        self.observers, self.seq, self.mid, self.up = [], 0, 1000, None
        self.blob = coap.blob_bytes(8192)

    def note(self, seq):
        body = f"seq={seq} uptime_ms={int(time.monotonic() * 1000)} value=1"
        return f"{body} crc={zlib.crc32(body.encode()):08x}".encode()

    def run(self):
        next_tick = time.monotonic() + 0.05
        while not self.stop.is_set():
            if time.monotonic() >= next_tick:
                self.seq += 1
                next_tick += 0.05
                for addr, token in self.observers:
                    self.mid += 1
                    t = coap.CON if self.seq % 10 == 0 else coap.NON
                    self.sock.sendto(coap.encode(M(t, coap.CONTENT, self.mid, token, [(coap.OBSERVE, coap.encode_uint(self.seq))],
                                                   self.note(self.seq))), addr)
            try:
                raw, addr = self.sock.recvfrom(2048)
            except socket.timeout:
                continue
            m = coap.decode(raw)
            if m.type in (coap.ACK, coap.RST) or m.code == 0:
                continue
            rsp = M(coap.ACK if m.type == coap.CON else coap.NON, coap.NOT_FOUND, m.mid if m.type == coap.CON else 7, m.token)
            if m.path == "/sensor":
                rsp.code, rsp.payload = coap.CONTENT, self.note(self.seq)
                if m.uint(coap.OBSERVE) == 0:
                    self.observers.append((addr, m.token))
                    rsp.options.append((coap.OBSERVE, coap.encode_uint(self.seq)))
                elif m.uint(coap.OBSERVE) == 1:
                    self.observers = [o for o in self.observers if o[1] != m.token]
            elif m.path == "/echo":
                rsp.code, rsp.payload = coap.CHANGED, m.payload
            elif m.path == "/blob":
                num, _, szx = m.block(coap.BLOCK2) or (0, False, 6)
                bs = 16 << szx
                more = (num + 1) * bs < len(self.blob)
                rsp.code, rsp.payload = coap.CONTENT, self.blob[num * bs:(num + 1) * bs]
                rsp.options += [(coap.ETAG, zlib.crc32(self.blob).to_bytes(4, "big")),
                                (coap.BLOCK2, coap.encode_block(num, more, szx)), (coap.SIZE2, coap.encode_uint(len(self.blob)))]
            elif m.path == "/upload":
                num, more, szx = m.block(coap.BLOCK1)
                if num == 0:
                    self.up = b""
                self.up += m.payload
                rsp.options.append((coap.BLOCK1, coap.encode_block(num, more, szx)))
                if more:
                    rsp.code = coap.CONTINUE
                else:
                    bad = sum(a != b for a, b in zip(self.up, coap.blob_bytes(len(self.up))))
                    rsp.code = coap.CHANGED
                    rsp.payload = f"bytes={len(self.up)} crc={zlib.crc32(self.up):08x} bad={bad} ms=1".encode()
            self.sock.sendto(coap.encode(rsp), addr)


def test_args(**kw):
    p = argparse.ArgumentParser()
    coap.add_test_args(p)
    args = p.parse_args([])
    args.host_ip = "127.0.0.1"
    for k, v in kw.items():
        setattr(args, k, v)
    return args


class AgainstFakeNode(unittest.TestCase):
    def setUp(self):
        self.node = FakeNode()
        self.node.start()

    def tearDown(self):
        self.node.stop.set()
        self.node.join(2)
        self.node.sock.close()

    def test_client_tests(self):
        args = test_args(tests=["latency", "non", "block2", "block1", "observe"], latency_n=10, latency_gap_ms=0,
                         non_n=40, block_runs=1, upload_kb=4, observe_s=1.2, obs_period_ms=50)
        args.coap_port = self.node.addr[1]
        record = coap.run_server_tests(args, "127.0.0.1")
        tests = record["tests"]
        for name in args.tests:
            self.assertTrue(tests[name]["passed"], (name, tests[name]))
        self.assertEqual(tests["block2"]["runs"][0]["bytes"], 8192)
        self.assertEqual(tests["non"]["received"], 40)
        self.assertEqual(tests["observe"]["gaps"], 0)
        self.assertGreater(tests["observe"]["con"], 0)

    def test_corrupt_blob_is_caught(self):
        self.node.blob = bytearray(self.node.blob)
        self.node.blob[5000] ^= 1  # the ETag follows the corrupt data, the pattern does not
        args = test_args(tests=["block2"], block_runs=1)
        args.coap_port = self.node.addr[1]
        self.assertFalse(coap.run_server_tests(args, "127.0.0.1")["tests"]["block2"]["passed"])


class HostServerDrops(unittest.TestCase):
    def test_withheld_then_answered_then_cached(self):
        args = test_args(coap_port=0, drop_schedule="4:1=2", giveup_at=[])
        server = coap.HostServer(args)
        port = server.ep.sock.getsockname()[1]
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.3)
        try:
            replies = []
            for mid, sends in ((1, 1), (2, 4)):
                raw = coap.encode(M(coap.CON, coap.GET, mid, b"tk", coap.path_options("/hello")))
                for _ in range(sends):
                    sock.sendto(raw, ("127.0.0.1", port))
                    try:
                        replies.append((mid, coap.decode(sock.recv(2048))))
                    except socket.timeout:
                        replies.append((mid, None))
            self.assertIsNotNone(replies[0][1])
            # index 1 is withheld twice, answered on the 3rd transmission, the 4th from the cache
            self.assertEqual([r is None for _, r in replies[1:]], [True, True, False, False])
            self.assertEqual(coap.encode(replies[3][1]), coap.encode(replies[4][1]))
            self.assertEqual(server.counts["withheld"], 2)
            self.assertEqual(server.counts["duplicate"], 1)
            # the timing check flags the 4th (after-reply) transmission and the fast intervals
            self.assertFalse(server.verdict()["passed"])
        finally:
            sock.close()
            server.close()


if __name__ == "__main__":
    unittest.main()
