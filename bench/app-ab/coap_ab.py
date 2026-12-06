#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""App A/B round 6: CoAP (RFC 7252) against apps/coap-node, standard library only.

    coap_ab.py run    --port P --interface IF --channel 6 --ssid S --bssid B \
        --image retail=R.bin --image ours=O.bin --rounds 3 --swap --output RUNS/NAME
    coap_ab.py client --board 10.42.0.23 [--tests latency,block2,...]     (one board, no flashing)
    coap_ab.py serve  --host-ip 10.42.0.1 [--drop-schedule ...]            (host server only)
    coap_ab.py report RUNS/NAME [...]

run, like iot_ab.py: the rig AP comes up once (NetworkManager, the rig's cloned BSSID, DHCP on
10.42.0.0/24); images alternate within each round (--swap reverses the order every other
round). Each run erases NVS, flashes the image, waits for "APP coap ready" and then
  --mode server (the board is the CoAP server; the host is the client):
    conformance  ping/RST, 4.04, 4.05, 4.02 Bad Option, NON request, separate response,
                 duplicate CON answered from the board's cache, duplicate NON ignored,
                 the board's own CON retransmissions when the host withholds its ACK
    latency      CON GET /sensor and CON PUT /echo, percentiles
    non          NON PUT /echo with a window of outstanding requests: throughput and loss
    block2       GET /blob block-wise, every byte and the ETag CRC checked
    block1       PUT /upload block-wise, the board's verdict checked
    observe      /sensor subscription for --observe-s: gaps, duplicates, reorders, jitter
    multicast    NON GET /.well-known/core to 224.0.1.187 (and ff02::fd with --ipv6) every
                 --mcast-period-s with the board otherwise idle: the board's reply rate
  --mode client (the board runs its CONFIG_APP_COAP_CLIENT plan against this host's server):
    the host server answers /hello, /sink and /upload, withholds its ACK on a schedule
    (--drop-schedule, --giveup-at), and checks every retransmission the board sends against
    RFC 7252 4.8: first timeout in [ACK_TIMEOUT, ACK_TIMEOUT * ACK_RANDOM_FACTOR), doubling,
    MAX_RETRANSMIT, and no retransmission of an acknowledged message.
The drops apply only to the host's own replies; nothing is injected over the air.
One directory per run with run.json and serial.log; summary.json for the session.
"""
import argparse
import gzip
from collections import defaultdict
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import queue
import random
import re
import signal
import socket
import statistics
import struct
import sys
import threading
import time
import zlib

HERE = Path(__file__).resolve().parent

# --- RFC 7252 codec ------------------------------------------------------------------------

CON, NON, ACK, RST = range(4)
TYPE_NAMES = ("CON", "NON", "ACK", "RST")
GET, POST, PUT, DELETE = 1, 2, 3, 4


def code(c, d):
    return c << 5 | d


CREATED, CHANGED, CONTENT, CONTINUE = code(2, 1), code(2, 4), code(2, 5), code(2, 31)
BAD_REQUEST, BAD_OPTION, NOT_FOUND, NOT_ALLOWED = code(4, 0), code(4, 2), code(4, 4), code(4, 5)
INCOMPLETE, TOO_LARGE = code(4, 8), code(4, 13)

IF_MATCH, URI_HOST, ETAG, IF_NONE_MATCH, OBSERVE, URI_PORT = 1, 3, 4, 5, 6, 7
URI_PATH, CONTENT_FORMAT, MAX_AGE, URI_QUERY, ACCEPT = 11, 12, 14, 15, 17
BLOCK2, BLOCK1, SIZE2, SIZE1 = 23, 27, 28, 60
TEXT, LINK_FORMAT, OCTETS = 0, 40, 42

# RFC 7252 4.8 / 4.8.2
ACK_TIMEOUT, ACK_RANDOM_FACTOR, MAX_RETRANSMIT = 2.0, 1.5, 4
MAX_TRANSMIT_WAIT = ACK_TIMEOUT * (2 ** (MAX_RETRANSMIT + 1) - 1) * ACK_RANDOM_FACTOR  # 93 s


class CoapError(ValueError):
    pass


def code_str(c):
    return f"{c >> 5}.{c & 31:02d}"


class Message:
    def __init__(self, type=CON, code=0, mid=0, token=b"", options=None, payload=b""):
        self.type, self.code, self.mid, self.token = type, code, mid, bytes(token)
        self.options = list(options or [])  # (number, bytes), any order; encode sorts stably
        self.payload = bytes(payload)

    def opt(self, number):
        for n, v in self.options:
            if n == number:
                return v
        return None

    def opts(self, number):
        return [v for n, v in self.options if n == number]

    def uint(self, number):
        v = self.opt(number)
        return None if v is None else decode_uint(v)

    @property
    def path(self):
        return "/" + "/".join(v.decode() for v in self.opts(URI_PATH))

    @property
    def query(self):
        return dict(v.decode().partition("=")[::2] for v in self.opts(URI_QUERY))

    def block(self, number):
        v = self.opt(number)
        return None if v is None else decode_block(v)

    def __repr__(self):
        return (f"<{TYPE_NAMES[self.type]} {code_str(self.code)} mid={self.mid} token={self.token.hex()} "
                f"opts={self.options} payload={len(self.payload)}B>")


def encode_uint(value):
    """Minimal-length unsigned integer option value (RFC 7252 3.2): 0 is empty."""
    return value.to_bytes((value.bit_length() + 7) // 8, "big") if value else b""


def decode_uint(data):
    return int.from_bytes(data, "big") if data else 0


def encode_block(num, more, szx):
    """RFC 7959 2.2: NUM | M | SZX, block size 2 ** (SZX + 4)."""
    if not 0 <= szx <= 6:
        raise CoapError(f"szx {szx}")
    return encode_uint(num << 4 | (8 if more else 0) | szx)


def decode_block(data):
    v = decode_uint(data)
    return v >> 4, bool(v & 8), v & 7


def _ext(value):
    if value < 13:
        return value, b""
    if value < 269:
        return 13, bytes([value - 13])
    if value < 65805:
        return 14, (value - 269).to_bytes(2, "big")
    raise CoapError(f"option delta/length {value} too large")


def encode(msg):
    if len(msg.token) > 8:
        raise CoapError("token longer than 8 bytes")
    out = bytearray([0x40 | msg.type << 4 | len(msg.token), msg.code]) + msg.mid.to_bytes(2, "big") + msg.token
    last = 0
    for number, value in sorted(msg.options, key=lambda o: o[0]):
        dn, de = _ext(number - last)
        ln, le = _ext(len(value))
        out += bytes([dn << 4 | ln]) + de + le + value
        last = number
    if msg.payload:
        out += b"\xff" + msg.payload
    return bytes(out)


def _read_ext(nibble, data, at):
    if nibble < 13:
        return nibble, at
    if nibble == 13:
        if at + 1 > len(data):
            raise CoapError("truncated extended option")
        return data[at] + 13, at + 1
    if nibble == 14:
        if at + 2 > len(data):
            raise CoapError("truncated extended option")
        return int.from_bytes(data[at:at + 2], "big") + 269, at + 2
    raise CoapError("reserved option nibble 15")


def decode(data):
    if len(data) < 4:
        raise CoapError("shorter than the 4-byte header")
    if data[0] >> 6 != 1:
        raise CoapError(f"version {data[0] >> 6}")
    tkl = data[0] & 15
    if tkl > 8:
        raise CoapError(f"token length {tkl}")
    if 4 + tkl > len(data):
        raise CoapError("truncated token")
    msg = Message(data[0] >> 4 & 3, data[1], int.from_bytes(data[2:4], "big"), data[4:4 + tkl])
    if msg.code == 0 and len(data) != 4:
        raise CoapError("empty message with token, options or payload")
    at, number = 4 + tkl, 0
    while at < len(data):
        if data[at] == 0xFF:
            if at + 1 == len(data):
                raise CoapError("payload marker with no payload")
            msg.payload = bytes(data[at + 1:])
            break
        head = data[at]
        delta, at = _read_ext(head >> 4, data, at + 1)
        length, at = _read_ext(head & 15, data, at)
        if at + length > len(data):
            raise CoapError("truncated option value")
        number += delta
        msg.options.append((number, bytes(data[at:at + length])))
        at += length
    return msg


def path_options(path):
    options = []
    path, _, query = path.partition("?")
    for seg in path.strip("/").split("/"):
        if seg:
            options.append((URI_PATH, seg.encode()))
    for item in query.split("&") if query else []:
        options.append((URI_QUERY, item.encode()))
    return options


def _split_unquoted(text, sep):
    parts, cur, quoted = [], "", False
    for ch in text:
        if ch == '"':
            quoted = not quoted
        if ch == sep and not quoted:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    return parts + [cur]


def parse_link_format(text):
    """RFC 6690: '</a>;rt="x";obs,</b>' -> {"/a": {"rt": "x", "obs": True}, "/b": {}}."""
    links = {}
    for item in _split_unquoted(text, ","):
        parts = _split_unquoted(item.strip(), ";")
        if not (parts[0].startswith("<") and parts[0].endswith(">")):
            continue
        attrs = {}
        for attr in parts[1:]:
            key, eq, value = attr.partition("=")
            attrs[key] = value.strip('"') if eq else True
        links[parts[0][1:-1]] = attrs
    return links


def blob_bytes(length, offset=0):
    """The board's blob_byte(i) = (i * 31) ^ (i >> 8) ^ (i >> 16), truncated to 8 bits."""
    return bytes((((i * 31) ^ (i >> 8) ^ (i >> 16)) & 0xFF) for i in range(offset, offset + length))


def sensor_check(payload):
    """'seq=N uptime_ms=T value=V crc=XXXXXXXX' with the CRC-32 over the text before ' crc='."""
    text = payload.decode(errors="replace")
    body, sep, crc = text.rpartition(" crc=")
    if not sep or not re.fullmatch(r"[0-9a-f]{8}", crc) or zlib.crc32(body.encode()) != int(crc, 16):
        return None
    fields = dict(f.split("=", 1) for f in body.split() if "=" in f)
    try:
        return {"seq": int(fields["seq"]), "uptime_ms": int(fields["uptime_ms"]), "value": int(fields["value"])}
    except (KeyError, ValueError):
        return None


# --- transport -----------------------------------------------------------------------------

class Endpoint:
    """A UDP socket with a receiver thread. ACK/RST go to the waiter for their MID, responses to
    the waiter for their token (CON responses are ACKed unless ack_filter says no), requests to
    on_request(t, addr, msg, raw)."""

    def __init__(self, bind=("0.0.0.0", 0), family=socket.AF_INET, sock=None):
        self.sock = sock or socket.socket(family, socket.SOCK_DGRAM)
        if sock is None:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind(bind)
        self.sock.settimeout(0.2)
        self.mid = random.randrange(65536)
        self.lock = threading.Lock()
        self.by_mid, self.by_token = {}, {}
        self.on_request = None
        # (addr, msg) -> None (ACK if expected, else RST), True (ACK) or False (withhold) for a CON response
        self.ack_filter = None
        self.unexpected = []
        self.bad = 0
        self.sent = 0
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def close(self):
        self.stop.set()
        self.thread.join(2)
        self.sock.close()

    def next_mid(self):
        with self.lock:
            self.mid = (self.mid + 1) & 0xFFFF
            return self.mid

    def send(self, addr, msg_or_raw):
        raw = msg_or_raw if isinstance(msg_or_raw, (bytes, bytearray)) else encode(msg_or_raw)
        self.sock.sendto(raw, addr)
        self.sent += 1
        return raw

    def _run(self):
        while not self.stop.is_set():
            try:
                raw, addr = self.sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                return
            t = time.monotonic()
            try:
                msg = decode(raw)
            except CoapError:
                self.bad += 1
                continue
            addr = addr[:2]
            if msg.type in (ACK, RST):
                with self.lock:
                    q = self.by_mid.get((addr[0], msg.mid))
                if q:
                    q.put((t, addr, msg, raw))
                else:
                    self.unexpected.append((t, addr, repr(msg)))
            elif msg.code >= 64:
                with self.lock:
                    q = self.by_token.get(msg.token)
                if msg.type == CON:
                    decision = self.ack_filter(addr, msg) if self.ack_filter else None
                    if decision is None:
                        self.send(addr, Message(ACK if q else RST, 0, msg.mid))
                    elif decision:
                        self.send(addr, Message(ACK, 0, msg.mid))
                if q:
                    q.put((t, addr, msg, raw))
                else:
                    self.unexpected.append((t, addr, repr(msg)))
            elif msg.code == 0:
                if msg.type == CON:
                    self.send(addr, Message(RST, 0, msg.mid))
            elif self.on_request:
                self.on_request(t, addr, msg, raw)

    def register(self, q, mid=None, host=None, token=None):
        with self.lock:
            if mid is not None:
                self.by_mid[(host, mid)] = q
            if token is not None:
                self.by_token[token] = q

    def unregister(self, mid=None, host=None, token=None):
        with self.lock:
            self.by_mid.pop((host, mid), None)
            if token is not None:
                self.by_token.pop(token, None)

    def request(self, addr, msg, ignore_responses=0, separate_timeout=15.0, timing=None):
        """One exchange. CON: retransmit per RFC 7252 4.8 until the ACK (piggybacked, or empty
        plus a separate response by token). NON: wait MAX_TRANSMIT_WAIT/10 for the response.
        ignore_responses: treat the first N piggybacked responses as lost (host side only).
        Returns a dict: response, latency, transmissions, ignored, outcome."""
        timing = timing or (ACK_TIMEOUT, ACK_RANDOM_FACTOR, MAX_RETRANSMIT)
        if not msg.token:
            msg.token = os.urandom(4)
        if msg.mid is None or msg.mid == 0:
            msg.mid = self.next_mid()
        q = queue.Queue()
        self.register(q, msg.mid if msg.type == CON else None, addr[0], msg.token)
        result = {"transmissions": 1, "ignored": [], "outcome": None, "response": None, "empty_ack": False}
        try:
            raw = self.send(addr, msg)
            t0 = time.monotonic()
            result["t0"] = t0
            timeout = timing[0] * random.uniform(1, timing[1]) if msg.type == CON else 3.0
            deadline = t0 + timeout
            acked = msg.type != CON
            while True:
                remaining = deadline - time.monotonic()
                try:
                    t, _, rsp, rraw = q.get(timeout=max(0, remaining))
                except queue.Empty:
                    if acked:
                        result["outcome"] = "timeout"
                        return result
                    if result["transmissions"] > timing[2]:
                        result["outcome"] = "giveup"
                        return result
                    self.send(addr, raw)
                    result["transmissions"] += 1
                    timeout *= 2
                    deadline = time.monotonic() + timeout
                    continue
                if rsp.type == RST:
                    result.update(outcome="rst", latency=t - t0, response=rsp)
                    return result
                if rsp.type == ACK and rsp.code == 0:
                    acked = True
                    result["empty_ack"] = True
                    result["ack_latency"] = t - t0
                    deadline = time.monotonic() + separate_timeout
                    continue
                if rsp.type == ACK and rsp.mid != msg.mid:
                    continue
                if rsp.token != msg.token:
                    continue
                if rsp.type == ACK and len(result["ignored"]) < ignore_responses:
                    result["ignored"].append(rraw)
                    continue  # "lost": the CON is retransmitted when its timer runs out
                result.update(outcome="ok", latency=t - t0, response=rsp, raw=rraw)
                return result
        finally:
            self.unregister(msg.mid if msg.type == CON else None, addr[0], msg.token)


# --- statistics ----------------------------------------------------------------------------

def pct(values, q):
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    k = (len(values) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (k - lo)


def summary_ms(values):
    values = [v * 1000 for v in values if v is not None]
    if not values:
        return {"n": 0}
    return {"n": len(values), "p50": round(pct(values, 0.5), 2), "p90": round(pct(values, 0.9), 2),
            "p99": round(pct(values, 0.99), 2), "max": round(max(values), 2), "mean": round(statistics.fmean(values), 2)}


# --- tests against the board's server ------------------------------------------------------

def con(code_, path, payload=b"", options=(), type_=CON):
    return Message(type_, code_, 0, b"", path_options(path) + list(options), payload)


def test_conformance(ep, board, args):
    checks = {}

    def check(name, ok, detail=None):
        checks[name] = {"ok": bool(ok)} | ({"detail": detail} if detail is not None else {})

    # CoAP ping: an empty CON is answered with RST (RFC 7252 4.3)
    mid = ep.next_mid()
    q = queue.Queue()
    ep.register(q, mid, board[0])
    ep.send(board, Message(CON, 0, mid))
    try:
        rsp = q.get(timeout=3)[2]
        check("ping_rst", rsp.type == RST and rsp.mid == mid)
    except queue.Empty:
        check("ping_rst", False, "no reply")
    ep.unregister(mid, board[0])
    r = ep.request(board, con(GET, "/.well-known/core"))
    links = parse_link_format(r["response"].payload.decode()) if r["outcome"] == "ok" else {}
    check("core", r["outcome"] == "ok" and r["response"].code == CONTENT and r["response"].uint(CONTENT_FORMAT) == LINK_FORMAT
          and {"/sensor", "/echo", "/blob", "/upload"} <= set(links) and links.get("/sensor", {}).get("obs") is True,
          sorted(links))
    r = ep.request(board, con(GET, "/nothing-here"))
    check("not_found", r["outcome"] == "ok" and r["response"].code == NOT_FOUND)
    r = ep.request(board, con(GET, "/echo"))
    check("method_not_allowed", r["outcome"] == "ok" and r["response"].code == NOT_ALLOWED)
    r = ep.request(board, con(GET, "/sensor", options=[(2049, b"x")]))  # unrecognized critical (odd) option
    check("bad_option", r["outcome"] == "ok" and r["response"].code == BAD_OPTION)
    r = ep.request(board, con(GET, "/sensor", options=[(2048, b"x")]))  # elective: ignored
    check("elective_ignored", r["outcome"] == "ok" and r["response"].code == CONTENT)
    r = ep.request(board, con(GET, "/sensor", type_=NON))
    check("non_request", r["outcome"] == "ok" and r["response"].type == NON and r["response"].code == CONTENT
          and sensor_check(r["response"].payload) is not None)
    r = ep.request(board, con(PUT, "/echo", b"x" * 1025))
    check("too_large", r["outcome"] == "ok" and r["response"].code == TOO_LARGE and r["response"].uint(SIZE1) == 1024)
    # separate response: empty ACK first, then a CON 2.05 by token, which the host ACKs
    r = ep.request(board, con(GET, "/separate?ms=300"))
    rsp = r["response"]
    check("separate", r["outcome"] == "ok" and r["empty_ack"] and rsp.type == CON and rsp.code == CONTENT
          and r["latency"] >= 0.29, {"ack_ms": round(r.get("ack_latency", 0) * 1000, 1),
                                      "rsp_ms": round(r.get("latency", 0) * 1000, 1)})
    r = ep.request(board, con(GET, "/separate?ms=200", type_=NON))
    check("separate_non", r["outcome"] == "ok" and r["response"].type == NON and r["latency"] >= 0.19)
    # deduplication: the first piggybacked response is "lost", the host retransmits per RFC
    # timing, and the board must answer the duplicate from its cache: the same bytes.
    dedup = []
    for i in range(args.dedup_n):
        payload = f"dedup {i} {os.urandom(6).hex()}".encode()
        r = ep.request(board, con(PUT, "/echo", payload, [(CONTENT_FORMAT, encode_uint(TEXT))]), ignore_responses=1)
        dedup.append({"outcome": r["outcome"], "transmissions": r["transmissions"],
                      "same_bytes": bool(r["ignored"]) and r.get("raw") == r["ignored"][0],
                      "echo": r["outcome"] == "ok" and r["response"].payload == payload})
    check("dedup_con", all(d["outcome"] == "ok" and d["transmissions"] == 2 and d["same_bytes"] and d["echo"]
                           for d in dedup), dedup)
    # a duplicated NON request (the host sends its own datagram twice) gets one response
    mid, token = ep.next_mid(), os.urandom(4)
    q = queue.Queue()
    ep.register(q, None, board[0], token)
    m = Message(NON, GET, mid, token, path_options("/sensor"))
    ep.send(board, m)
    ep.send(board, m)
    got = []
    deadline = time.monotonic() + 2.5
    while time.monotonic() < deadline:
        try:
            got.append(q.get(timeout=max(0, deadline - time.monotonic())))
        except queue.Empty:
            break
    ep.unregister(None, board[0], token)
    check("dedup_non", len(got) == 1, len(got))
    # The board's own CON (the separate response): the host withholds its ACK N times; the
    # board must retransmit with RFC 7252 timing.
    rtx = []
    for drops in args.separate_drops:
        seen = []

        def ack_filter(addr, msg, seen=seen, drops=drops):
            seen.append(time.monotonic())
            return len(seen) > drops
        ep.ack_filter = ack_filter
        r = ep.request(board, con(GET, "/separate?ms=100"))
        deadline = time.monotonic() + ACK_TIMEOUT * ACK_RANDOM_FACTOR * 2 ** (drops + 1) + 1
        while len(seen) <= drops and time.monotonic() < deadline:
            time.sleep(0.05)
        time.sleep(1.0)  # an extra retransmission after the ACK would show up here
        ep.ack_filter = None
        verdict = check_backoff(seen, drops, args)
        rtx.append({"drops": drops, "arrivals": [round(t - seen[0], 3) for t in seen] if seen else [], **verdict})
    check("server_backoff", all(v["ok"] for v in rtx), rtx)
    return {"checks": checks, "passed": all(c["ok"] for c in checks.values())}


def test_latency(ep, board, args):
    out = {}
    for kind, n in (("get", args.latency_n), ("put", args.latency_n)):
        lat, transmissions, bad = [], [], 0
        for i in range(n):
            if kind == "get":
                r = ep.request(board, con(GET, "/sensor"))
                ok = r["outcome"] == "ok" and r["response"].code == CONTENT and sensor_check(r["response"].payload)
            else:
                payload = f"put {i} ".encode().ljust(64, b"p")
                r = ep.request(board, con(PUT, "/echo", payload))
                ok = r["outcome"] == "ok" and r["response"].code == CHANGED and r["response"].payload == payload
            bad += not ok
            transmissions.append(r["transmissions"])
            lat.append(r.get("latency") if ok else None)
            if args.latency_gap_ms:
                time.sleep(args.latency_gap_ms / 1000)
        out[kind] = summary_ms(lat) | {"failed": bad, "host_retransmissions": sum(transmissions) - len(transmissions)}
    out["passed"] = out["get"]["failed"] == 0 and out["put"]["failed"] == 0
    return out


def test_non(ep, board, args):
    """NON PUT /echo with up to --non-window requests outstanding; a request with no response
    after 2 s counts as lost (NON is not retransmitted)."""
    q = queue.Queue()
    outstanding = {}
    payload_len = args.non_payload
    sent = received = bad = 0
    lost = 0
    tokens = []
    t0 = time.monotonic()
    first = last = None
    while sent < args.non_n or outstanding:
        while sent < args.non_n and len(outstanding) < args.non_window:
            token = struct.pack(">I", sent + 1)
            body = blob_bytes(payload_len, sent * 7)
            ep.register(q, None, board[0], token)
            ep.send(board, Message(NON, PUT, ep.next_mid(), token, path_options("/echo"), body))
            outstanding[token] = (time.monotonic(), body)
            tokens.append(token)
            sent += 1
        try:
            t, _, rsp, _ = q.get(timeout=0.2)
            item = outstanding.pop(rsp.token, None)
            if item:
                received += 1
                first = first or t
                last = t
                bad += rsp.code != CHANGED or rsp.payload != item[1]
                ep.unregister(None, board[0], rsp.token)
        except queue.Empty:
            pass
        now = time.monotonic()
        for token, (ts, _) in list(outstanding.items()):
            if now - ts > 2:
                del outstanding[token]
                ep.unregister(None, board[0], token)
                lost += 1
    elapsed = (last or time.monotonic()) - t0
    return {"sent": sent, "received": received, "lost": lost, "bad": bad, "seconds": round(elapsed, 3),
            "msgs_per_s": round(received / elapsed, 1) if elapsed else None,
            "kib_per_s": round(received * payload_len / 1024 / elapsed, 1) if elapsed else None,
            "window": args.non_window, "payload": payload_len, "passed": bad == 0 and received > 0}


def test_block2(ep, board, args):
    runs = []
    for i in range(args.block_runs):
        data, num, size, etag, failure, rtx = bytearray(), 0, None, None, None, 0
        t0 = time.monotonic()
        while True:
            r = ep.request(board, con(GET, "/blob", options=[(BLOCK2, encode_block(num, False, args.szx))]))
            rtx += r["transmissions"] - 1
            if r["outcome"] != "ok" or r["response"].code != CONTENT:
                failure = f"block {num}: {r['outcome']} {r['response']}"
                break
            rsp = r["response"]
            bnum, more, szx = rsp.block(BLOCK2)
            if bnum != num or szx != args.szx:
                failure = f"block {num}: got {bnum}/{szx}"
                break
            size, this_etag = rsp.uint(SIZE2), rsp.opt(ETAG)
            if etag is not None and this_etag != etag:
                failure = f"etag changed at block {num}"
                break
            etag = this_etag
            data += rsp.payload
            num += 1
            if not more:
                break
        seconds = time.monotonic() - t0
        good = (failure is None and len(data) == size and bytes(data) == blob_bytes(size)
                and etag is not None and int.from_bytes(etag, "big") == zlib.crc32(data))
        runs.append({"bytes": len(data), "size2": size, "blocks": num, "seconds": round(seconds, 3),
                     "kib_s": round(len(data) / 1024 / seconds, 1), "verified": good, "host_retransmissions": rtx,
                     "failure": failure, "etag": etag.hex() if etag else None})
    return {"runs": runs, "kib_s_median": statistics.median(r["kib_s"] for r in runs),
            "passed": all(r["verified"] for r in runs)}


def test_block1(ep, board, args):
    runs = []
    total = args.upload_kb * 1024
    bs = 16 << args.szx
    body = blob_bytes(total)
    for i in range(args.block_runs):
        failure, rtx, verdict = None, 0, None
        t0 = time.monotonic()
        blocks = (total + bs - 1) // bs
        for num in range(blocks):
            more = num + 1 < blocks
            options = [(BLOCK1, encode_block(num, more, args.szx)), (CONTENT_FORMAT, encode_uint(OCTETS))]
            if num == 0:
                options.append((SIZE1, encode_uint(total)))
            r = ep.request(board, con(PUT, "/upload", body[num * bs:(num + 1) * bs], options))
            rtx += r["transmissions"] - 1
            rsp = r["response"]
            if r["outcome"] != "ok" or rsp.code != (CONTINUE if more else CHANGED) or rsp.block(BLOCK1)[0] != num:
                failure = f"block {num}: {r['outcome']} {rsp}"
                break
            if not more:
                verdict = dict(f.split("=", 1) for f in rsp.payload.decode().split())
        seconds = time.monotonic() - t0
        good = (failure is None and verdict and int(verdict["bytes"]) == total and int(verdict["bad"]) == 0
                and int(verdict["crc"], 16) == zlib.crc32(body))
        runs.append({"bytes": total, "blocks": blocks, "seconds": round(seconds, 3),
                     "kib_s": round(total / 1024 / seconds, 1), "verified": bool(good), "board": verdict,
                     "host_retransmissions": rtx, "failure": failure})
    return {"runs": runs, "kib_s_median": statistics.median(r["kib_s"] for r in runs),
            "passed": all(r["verified"] for r in runs)}


def analyze_observe(notes, period_s):
    """notes: [(host_time, seq, board_uptime_ms, mid, type)] in arrival order. Gaps, duplicates and
    reorders by sequence number; jitter from host inter-arrival times and from the delivery
    delay (host time minus board time, minimum subtracted)."""
    seqs = [n[1] for n in notes]
    out = {"received": len(notes)}
    if not seqs:
        return out | {"gaps": None}
    seen, dup, reorder, top = set(), 0, 0, -1
    for s in seqs:
        if s in seen:
            dup += 1
            continue
        if s < top:
            reorder += 1
        seen.add(s)
        top = max(top, s)
    first, last = min(seen), max(seen)
    missing = (last - first + 1) - len(seen)
    unique = sorted({n[1]: n for n in notes}.values(), key=lambda n: n[1])
    inter = [b[0] - a[0] for a, b in zip(unique, unique[1:]) if b[1] == a[1] + 1]
    deviation = [abs(x - period_s) for x in inter]
    delays = [n[0] - n[2] / 1000 for n in unique]
    base = min(delays)
    delivery = [d - base for d in delays]
    board_inter = [(b[2] - a[2]) / 1000 for a, b in zip(unique, unique[1:]) if b[1] == a[1] + 1]
    return out | {
        "first_seq": first, "last_seq": last, "expected": last - first + 1, "unique": len(seen), "gaps": missing,
        "loss_pct": round(100 * missing / (last - first + 1), 3), "duplicates": dup, "reorders": reorder,
        "interarrival_ms": summary_ms(inter), "interarrival_stdev_ms": round(statistics.pstdev(inter) * 1000, 2) if inter else None,
        "jitter_ms": summary_ms(deviation),
        "delivery_ms": summary_ms(delivery),
        "board_interval_ms": summary_ms(board_inter),
        "con": sum(1 for n in notes if n[4] == CON), "mid_duplicates": len(notes) - len({(n[3]) for n in notes})}


def test_observe(ep, board, args):
    token = os.urandom(4)
    q = queue.Queue()
    ep.register(q, None, board[0], token)
    notes, bad = [], 0
    try:
        r = ep.request(board, Message(CON, GET, 0, token, [(OBSERVE, b"")] + path_options("/sensor")))
        if r["outcome"] != "ok" or r["response"].uint(OBSERVE) is None:
            return {"passed": False, "detail": f"registration: {r['outcome']} {r['response']}"}
        ep.register(q, None, board[0], token)  # request() unregistered the token
        t_end = time.monotonic() + args.observe_s
        while time.monotonic() < t_end:
            try:
                t, _, rsp, _ = q.get(timeout=0.5)
            except queue.Empty:
                continue
            if rsp.type == ACK:
                continue
            info = sensor_check(rsp.payload)
            if info is None or rsp.uint(OBSERVE) != info["seq"] & 0xFFFFFF:
                bad += 1
                continue
            notes.append((t, info["seq"], info["uptime_ms"], rsp.mid, rsp.type))
    finally:
        ep.unregister(None, board[0], token)
        dereg = ep.request(board, Message(CON, GET, 0, token, [(OBSERVE, encode_uint(1))] + path_options("/sensor")))
    result = analyze_observe(notes, args.obs_period_ms / 1000)
    result |= {"bad": bad, "seconds": args.observe_s, "deregistered": dereg["outcome"] == "ok",
               "expected_by_time": int(args.observe_s * 1000 / args.obs_period_ms)}
    result["passed"] = bad == 0 and result.get("gaps") is not None and result["deregistered"]
    return result


def test_multicast(args, board_ip, board_ip6=None):
    """Every --mcast-period-s, a NON GET /.well-known/core to the group; replies counted per
    probe, from the board's address, within the period."""
    probes = []
    socks = []
    s4 = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s4.bind((args.host_ip, 0))
    s4.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(args.host_ip))
    s4.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
    s4.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 0)
    socks.append(("ipv4", s4, ("224.0.1.187", args.coap_port)))
    if args.ipv6:
        index = socket.if_nametoindex(args.interface)
        s6 = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
        s6.bind(("::", 0))
        s6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_IF, index)
        s6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_HOPS, 1)
        s6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_LOOP, 0)
        socks.append(("ipv6", s6, ("ff02::fd", args.coap_port, 0, index)))
    eps = {name: Endpoint(sock=s) for name, s, _ in socks}
    try:
        t_end = time.monotonic() + args.mcast_s
        i = 0
        while time.monotonic() < t_end:
            for name, s, group in socks:
                ep = eps[name]
                token = os.urandom(4)
                q = queue.Queue()
                ep.register(q, None, None, token)
                t0 = time.monotonic()
                ep.send(group, Message(NON, GET, ep.next_mid(), token, path_options("/.well-known/core")))
                replies = []
                deadline = t0 + args.mcast_period_s / len(socks) - 0.05
                while time.monotonic() < deadline:
                    try:
                        t, addr, rsp, _ = q.get(timeout=max(0, deadline - time.monotonic()))
                    except queue.Empty:
                        break
                    replies.append({"ms": round((t - t0) * 1000, 1), "from": addr[0], "type": TYPE_NAMES[rsp.type],
                                    "code": code_str(rsp.code),
                                    "ok": rsp.code == CONTENT and b"</sensor>" in rsp.payload})
                ep.unregister(None, None, token)
                probes.append({"i": i, "family": name, "replies": replies})
            i += 1
    finally:
        for ep in eps.values():
            ep.close()
    out = {"probes": len(probes)}
    for name, _, _ in socks:
        mine = [p for p in probes if p["family"] == name]
        from_board = [[r for r in p["replies"] if r["ok"] and (name == "ipv6" or r["from"] == board_ip)] for p in mine]
        answered = sum(1 for f in from_board if f)
        out[name] = {"probes": len(mine), "answered": answered, "reply_rate": round(answered / len(mine), 4) if mine else None,
                     "extra_replies": sum(max(0, len(f) - 1) for f in from_board),
                     "reply_ms": summary_ms([f[0]["ms"] / 1000 for f in from_board if f]),
                     "non": all(r["type"] == "NON" for f in from_board for r in f)}
    # The reply rate is the measurement (it depends on the AP's group-addressed delivery to a
    # dozing station); the test itself fails only on a malformed or non-NON reply.
    out["passed"] = all(out[name]["non"] for name, _, _ in socks) and len(probes) > 0
    out["detail"] = probes
    return out


SERVER_TESTS = ("conformance", "latency", "non", "block2", "block1", "observe", "multicast")


def run_server_tests(args, board_ip, board_ip6=None, record=None, serial_log=None):
    record = record if record is not None else {}
    ep = Endpoint((args.host_ip, 0))
    board = (board_ip, args.coap_port)
    results = record.setdefault("tests", {})
    try:
        for name in args.tests:
            t0 = time.monotonic()
            print(f"    {name} ...", flush=True)
            try:
                if name == "multicast":
                    results[name] = test_multicast(args, board_ip, board_ip6)
                else:
                    results[name] = globals()[f"test_{name}"](ep, board, args)
            except Exception as exc:  # a broken test is a failed test, not a crashed session
                results[name] = {"passed": False, "error": f"{type(exc).__name__}: {exc}"}
            results[name]["test_seconds"] = round(time.monotonic() - t0, 1)
            if serial_log is not None:
                results[name]["board_status"] = last_status(serial_log)
            print(f"    {name}: {'pass' if results[name].get('passed') else 'FAIL'} "
                  f"({results[name]['test_seconds']} s)", flush=True)
    finally:
        record["host_unexpected"] = ep.unexpected[:50]
        record["host_bad_datagrams"] = ep.bad
        ep.close()
    return record


# --- host server for the board's client mode -----------------------------------------------

def parse_schedule(text):
    """'40:7=1,19=2,31=3': within each period of 40 new requests, withhold the host's reply to
    the 7th one once, the 19th twice and the 31st three times (0-based positions)."""
    if not text:
        return 0, {}
    period, _, items = text.partition(":")
    return int(period), {int(k): int(v) for k, v in (x.split("=") for x in items.split(",") if x)}


def check_backoff(arrivals, drops, args, gave_up=False):
    """Arrival times of one CON message (first transmission first) whose ACK was withheld
    `drops` times. RFC 7252 4.8: the first timeout T0 is in [ACK_TIMEOUT, ACK_TIMEOUT *
    ACK_RANDOM_FACTOR) and each later one doubles, so retransmission k leaves at T0 * (2**k - 1);
    at most MAX_RETRANSMIT retransmissions. T0 is fitted to the arrivals (least squares) and each
    arrival must lie within the tolerance of that schedule: a frame delayed over the air (a
    dozing station's MAC retries) then shows up as its own delay, not doubled into the next
    interval's ratio."""
    tol = args.rtx_tolerance_s
    expected = min(drops, MAX_RETRANSMIT) + 1
    intervals = [b - a for a, b in zip(arrivals, arrivals[1:])]
    problems = []
    if len(arrivals) != expected:
        problems.append(f"{len(arrivals)} transmissions, expected {expected}")
    t0 = residuals = None
    if len(arrivals) > 1:
        offsets = [t - arrivals[0] for t in arrivals[1:]]
        model = [2 ** k - 1 for k in range(1, len(arrivals))]
        t0 = sum(o * m for o, m in zip(offsets, model)) / sum(m * m for m in model)
        residuals = [o - t0 * m for o, m in zip(offsets, model)]
        if not ACK_TIMEOUT - tol <= t0 <= ACK_TIMEOUT * ACK_RANDOM_FACTOR + tol:
            problems.append(f"initial timeout {t0:.3f} s outside [2, 3) s")
        for k, (r, o) in enumerate(zip(residuals, offsets), 1):
            if abs(r) > tol + args.rtx_tolerance_rel * o:
                problems.append(f"retransmission {k} at {o:.3f} s, {r:+.3f} s off T0*(2^k-1) (T0 {t0:.3f} s)")
    return {"ok": not problems, "transmissions": len(arrivals), "intervals_s": [round(x, 3) for x in intervals],
            "t0_s": round(t0, 4) if t0 is not None else None,
            "residuals_s": [round(r, 4) for r in residuals] if residuals else [], "problems": problems}


def rejudge(session, args):
    """Recompute the client-mode RFC verdicts of a session from the stored intervals."""
    for path in sorted(Path(session).glob("r*-*/run.json")):
        record = json.loads(path.read_text())
        server = record.get("server")
        if not server:
            continue
        problems = []
        for row in server["rows"]:
            arrivals = [0.0]
            for x in row["intervals_s"]:
                arrivals.append(arrivals[-1] + x)
            keep = {k: row[k] for k in ("index", "drops", "path", "mid")}
            row.clear()
            row.update(check_backoff(arrivals, keep["drops"], args) | keep)
            if not row["ok"]:
                problems.append(row)
        server["problems"] = problems
        server["passed"] = (not problems and server["sink_bad"] == 0 and all(u["bad"] == 0 for u in server["uploads"]))
        done = record.get("client_done") or {}
        passed = (server["passed"] and record["board_timeouts"]["ok"] and int(done.get("fail", -1)) == len(args.giveup_at)
                  and not record["serial"]["panics"])
        record["outcome"] = "passed" if passed else "failed"
        record["rejudged"] = "check_backoff fitted T0 (coap_ab.py rejudge)"
        path.write_text(json.dumps(record, indent=1) + "\n")
        print(path.parent.name, record["outcome"], [p["problems"] for p in problems])


class HostServer:
    """The host's CoAP server for the board's client plan: /hello (GET), /sink (PUT, 63-byte
    text whose last 8 characters are the CRC-32 of the first 55) and /upload (PUT, Block1,
    blob_bytes checked). Replies are piggybacked. The reply to a scheduled fraction of the new
    requests is withheld (as if the request were lost) for the first N transmissions."""

    def __init__(self, args, schedule=None, giveup_at=None):
        self.args = args
        self.period, self.positions = schedule if schedule is not None else parse_schedule(args.drop_schedule)
        self.giveup_at = set(giveup_at if giveup_at is not None else args.giveup_at)
        self.lock = threading.Lock()
        self.order = {}        # (host, mid) -> index of first arrival
        self.arrivals = defaultdict(list)
        self.info = {}         # (host, mid) -> dict(kind, drops, ...)
        self.cache = {}        # (host, mid) -> reply bytes
        self.upload = None
        self.uploads = []
        self.counts = defaultdict(int)
        self.ep = Endpoint((args.host_ip, args.coap_port))
        self.ep.on_request = self.on_request

    def close(self):
        self.ep.close()

    def drops_for(self, index):
        if index in self.giveup_at:
            return MAX_RETRANSMIT + 1
        if not self.period:
            return 0
        return self.positions.get(index % self.period, 0)

    def on_request(self, t, addr, msg, raw):
        key = (addr[0], msg.mid)
        with self.lock:
            self.arrivals[key].append(t)
            if key not in self.order:
                index = len(self.order)
                self.order[key] = index
                self.info[key] = {"index": index, "drops": self.drops_for(index), "path": msg.path,
                                  "type": TYPE_NAMES[msg.type], "block1": msg.block(BLOCK1)}
            info = self.info[key]
            n = len(self.arrivals[key])
            if msg.type == CON and n <= info["drops"]:
                self.counts["withheld"] += 1
                return
            if key in self.cache:
                self.counts["duplicate"] += 1
                if msg.type == CON:
                    self.ep.send(addr, self.cache[key])
                return
            reply = self.handle(msg)
            reply.type, reply.token = (ACK, msg.token) if msg.type == CON else (NON, msg.token)
            reply.mid = msg.mid if msg.type == CON else self.ep.next_mid()
            raw_reply = encode(reply)
            self.cache[key] = raw_reply
            self.ep.send(addr, raw_reply)
            info["code"] = code_str(reply.code)

    def handle(self, msg):
        path = msg.path
        self.counts[path] += 1
        if path == "/hello" and msg.code == GET:
            return Message(code=CONTENT, options=[(CONTENT_FORMAT, b"")], payload=f"hello {self.counts[path]}".encode())
        if path == "/sink" and msg.code in (PUT, POST):
            text = msg.payload
            ok = len(text) == 63 and re.fullmatch(rb"[0-9a-f]{8}", text[55:]) and zlib.crc32(text[:55]) == int(text[55:], 16)
            self.counts["sink_ok" if ok else "sink_bad"] += 1
            return Message(code=CHANGED if ok else BAD_REQUEST)
        if path == "/upload" and msg.code in (PUT, POST):
            block = msg.block(BLOCK1) or (0, False, 6)
            num, more, szx = block
            bs = 16 << szx
            if num == 0:
                self.upload = {"next": 0, "bytes": 0, "crc": 0, "bad": 0, "size1": msg.uint(SIZE1), "t0": time.monotonic()}
            up = self.upload
            if up is None or num != up["next"]:
                return Message(code=INCOMPLETE)
            expect = blob_bytes(len(msg.payload), num * bs)
            up["bad"] += sum(a != b for a, b in zip(msg.payload, expect))
            up["crc"] = zlib.crc32(msg.payload, up["crc"])
            up["bytes"] += len(msg.payload)
            up["next"] = num + 1
            if more:
                return Message(code=CONTINUE, options=[(BLOCK1, encode_block(num, True, szx))])
            self.uploads.append(dict(up, seconds=round(time.monotonic() - up["t0"], 3)))
            self.upload = None
            return Message(code=CHANGED, options=[(BLOCK1, encode_block(num, False, szx))],
                           payload=f"bytes={up['bytes']} crc={up['crc']:08x} bad={up['bad']}".encode())
        return Message(code=NOT_FOUND)

    def verdict(self):
        """Every request's transmissions against its drop count and RFC 7252 4.8 timing."""
        rows, problems = [], []
        with self.lock:
            for key, info in sorted(self.info.items(), key=lambda kv: kv[1]["index"]):
                arrivals = self.arrivals[key]
                v = check_backoff(arrivals, info["drops"], self.args)
                v |= {"index": info["index"], "drops": info["drops"], "path": info["path"], "mid": key[1]}
                rows.append(v)
                if not v["ok"]:
                    problems.append(v)
        retransmitted = [r for r in rows if r["drops"]]
        firsts = [r["intervals_s"][0] for r in retransmitted if r["intervals_s"]]
        ratios = [b / a for r in retransmitted for a, b in zip(r["intervals_s"], r["intervals_s"][1:])]
        resid = [abs(x) for r in retransmitted for x in r.get("residuals_s", [])]
        return {"requests": len(rows), "with_drops": len(retransmitted),
                "withheld": self.counts["withheld"], "duplicates_after_reply": self.counts["duplicate"],
                "board_retransmissions": sum(r["transmissions"] - 1 for r in rows),
                "spurious": sum(1 for r in rows if not r["drops"] and r["transmissions"] > 1),
                "first_timeout_s": {"n": len(firsts), "min": round(min(firsts), 3) if firsts else None,
                                    "max": round(max(firsts), 3) if firsts else None,
                                    "mean": round(statistics.fmean(firsts), 3) if firsts else None},
                "doubling_ratio": {"n": len(ratios), "min": round(min(ratios), 4) if ratios else None,
                                   "max": round(max(ratios), 4) if ratios else None},
                "max_residual_s": round(max(resid), 4) if resid else None,
                "problems": problems, "uploads": self.uploads,
                "sink_ok": self.counts["sink_ok"], "sink_bad": self.counts["sink_bad"],
                "passed": not problems and self.counts["sink_bad"] == 0
                and all(u["bad"] == 0 for u in self.uploads), "rows": rows}


# --- rig runs ------------------------------------------------------------------------------

def fields(line):
    return dict(f.split("=", 1) for f in line.split() if "=" in f)


def last_status(serial_log):
    for _, line in reversed(serial_log.lines):
        if line.startswith("APP status "):
            return fields(line)
    return None


def one_run(args, name, round_index, image, directory):
    from run_ab import RigError, SerialLog, esptool  # noqa: F401 (pyserial, rig python only)
    directory.mkdir(parents=True)
    record = {"mode": args.mode, "round": round_index, "image": name,
              "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
              "started_utc": datetime.now(timezone.utc).isoformat()}
    timings = record["seconds"] = {}
    t0 = time.monotonic()
    flash_log = directory / "flash.log"
    esptool(args.port, flash_log, "--after", "no-reset", "erase-region", "0x9000", "0x6000")
    esptool(args.port, flash_log, "--after", "watchdog-reset", "write-flash", "0x10000", str(image))
    timings["flash"] = round(time.monotonic() - t0, 1)
    server = HostServer(args) if args.mode == "client" else None
    serial_log = SerialLog(args.port, directory / "serial.log")
    serial_log.start()
    try:
        t1 = time.monotonic()
        found = serial_log.wait_for(r"^APP ip=(\d+\.\d+\.\d+\.\d+)", args.ip_timeout)
        if not found:
            record["outcome"] = "no_ip"
            return record
        record["board_ip"] = found[1][1]
        timings["to_ip"] = round(serial_log.lines[found[0]][0] - t1, 2)
        ready = serial_log.wait_for(r"^APP coap ready (.*)$", 10, found[0])
        if not ready:
            record["outcome"], record["detail"] = "failed", "no APP coap ready"
            return record
        record["ready"] = fields(ready[1][1])
        ip6 = serial_log.wait_for(r"^APP ip6=(\S+)", 3, 0)
        record["board_ip6"] = ip6[1][1] if ip6 else None
        t2 = time.monotonic()
        if args.mode == "server":
            time.sleep(args.settle_s)
            run_server_tests(args, record["board_ip"], record["board_ip6"], record, serial_log)
            passed = all(t.get("passed") for t in record["tests"].values())
        else:
            done = serial_log.wait_for(r"^APP coap client done (.*)$", args.timeout, ready[0])
            time.sleep(1)
            record["client_done"] = fields(done[1][1]) if done else None
            record["server"] = server.verdict()
            lines = [l for _, l in serial_log.lines]
            reqs = [fields(l) for l in lines if l.startswith("APP coap req ")]
            record["board_requests"] = summarize_board_requests(reqs)
            record["board_rtx_lines"] = [fields(l) for l in lines if l.startswith("APP coap rtx ")]
            record["board_giveups"] = [fields(l) for l in lines if l.startswith("APP coap giveup ")]
            record["board_timeouts"] = check_board_timeouts(record["board_rtx_lines"])
            expected_fail = len(args.giveup_at)
            passed = (done is not None and record["server"]["passed"] and record["board_timeouts"]["ok"]
                      and int(record["client_done"].get("fail", -1)) == expected_fail)
        timings["scenario"] = round(time.monotonic() - t2, 1)
        status = serial_log.wait_for(r"^APP status (.*)$", 8, len(serial_log.lines))
        record["final_status"] = fields(status[1][1]) if status else last_status(serial_log)
        record["outcome"] = "passed" if passed else "failed"
        if serial_log.error:
            record["outcome"], record["detail"] = "failed", f"serial lost: {serial_log.error}"
    finally:
        if server:
            server.close()
        serial_log.stop.set()
        serial_log.join(5)
        lines = [l for _, l in serial_log.lines]
        record["serial"] = {
            "disconnect_lines": [l for l in lines if l.startswith("APP disconnected")],
            "connects": sum(l.startswith("APP connected") for l in lines),
            "resets": sum(1 for l in lines if l.startswith("ESP-ROM:")),
            "panics": [l for l in lines if "Guru Meditation" in l or "abort()" in l or "assert" in l.lower()],
        }
        if record["serial"]["panics"] and record.get("outcome") == "passed":
            record["outcome"] = "failed"
        timings["total"] = round(time.monotonic() - t0, 1)
        (directory / "run.json").write_text(json.dumps(record, indent=1) + "\n")
    return record


def summarize_board_requests(reqs):
    out = {}
    for kind in ("get", "put", "block", "upload"):
        items = [r for r in reqs if r.get("kind") == kind]
        clean = [int(r["ms"]) / 1000 for r in items if r.get("ok") == "1" and r.get("rtx", "0") == "0"]
        out[kind] = summary_ms(clean) | {"n": len(items), "ok": sum(r.get("ok") == "1" for r in items),
                                          "with_rtx": sum(r.get("rtx", "0") != "0" for r in items)}
    return out


def check_board_timeouts(rtx_lines):
    """The board's own record of its timers: each retransmission line gives the next timeout,
    which must be the initial one (in [2000, 3000) ms) doubled once per retransmission."""
    problems = []
    for line in rtx_lines:
        n, timeout = int(line["n"]), int(line["next_timeout_ms"])
        initial = timeout / 2 ** n
        if not 2000 <= initial < 3000:
            problems.append(line)
    return {"ok": not problems, "lines": len(rtx_lines), "problems": problems}


def session(args):
    import run_ab
    from run_ab import RigError, lock, start_ap
    images = []
    for item in args.image:
        name, _, path = item.partition("=")
        if not Path(path).is_file():
            raise SystemExit(f"no image {path}")
        images.append((name, Path(path)))
    args.output.mkdir(parents=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    summary = {"mode": args.mode, "started_utc": datetime.now(timezone.utc).isoformat(), "argv": sys.argv[1:],
               "runs": [], "images": {n: str(p) for n, p in images}}
    started = time.monotonic()
    with (args.output / "rig.log").open("a") as log, ExitStack() as stack:
        lock(stack, f"c3-{args.port.name}.lock", args.lock_timeout)
        lock(stack, f"c3-ap-{args.interface}.lock", args.lock_timeout)
        try:
            ap_stack = stack.enter_context(ExitStack())
            _, info = start_ap(ap_stack, args, "wpa2", log, ipv6_method="link-local" if args.ipv6 else "disabled")
            (args.output / "ap-wpa2.txt").write_text(info + "\n")
            for round_index in range(args.rounds):
                order = images if round_index % 2 == 0 or not args.swap else images[::-1]
                for name, image in order:
                    directory = args.output / f"r{round_index + 1}-{name}"
                    print(f"coap {args.mode} round {round_index + 1}: {name}", flush=True)
                    try:
                        record = one_run(args, name, round_index + 1, image, directory)
                    except RigError as exc:
                        record = {"round": round_index + 1, "image": name, "outcome": "inconclusive", "detail": str(exc)}
                    summary["runs"].append({k: record.get(k) for k in ("round", "image", "outcome", "detail", "seconds",
                                                                       "board_ip")} | {"directory": directory.name})
                    print(f"  -> {record.get('outcome')} {record.get('detail') or ''} {record.get('seconds')}", flush=True)
        finally:
            summary["seconds"] = round(time.monotonic() - started, 1)
            (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return 0 if {r["outcome"] for r in summary["runs"]} == {"passed"} else 1


# --- report --------------------------------------------------------------------------------

def _get(d, *path):
    for p in path:
        if not isinstance(d, dict):
            return None
        d = d.get(p)
    return d


def _join(values, fmt="{}"):
    return " / ".join("-" if v is None else fmt.format(v) for v in values)


def report(sessions):
    lines = []
    for s in sessions:
        s = Path(s)
        runs = []
        for path in sorted(s.glob("r*-*/run.json*")):
            raw = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
            runs.append(json.loads(raw))
        if not runs:
            continue
        lines.append(f"## {s.name} ({runs[0].get('mode')})\n")
        by_image = defaultdict(list)
        for r in runs:
            by_image[r["image"]].append(r)
        if runs[0].get("mode") == "server":
            lines.append("| image | runs | pass | GET p50/p90/p99 ms | PUT p50/p90/p99 ms | host rtx (lat) | NON msg/s (lost) "
                         "| Block2 KiB/s | Block1 KiB/s | Observe recv/expected, gaps, dup, reorder | jitter p50/p99 ms "
                         "| delivery p99 ms | mcast4 reply rate | mcast6 reply rate | mcast reply p50 ms | board rtx_sent / rtx_recv / dup | min heap |")
            lines.append("|" + "---|" * 17)
            for image, rs in by_image.items():
                t = [r.get("tests", {}) for r in rs]
                g = [_get(x, "latency", "get") or {} for x in t]
                p = [_get(x, "latency", "put") or {} for x in t]
                o = [x.get("observe", {}) for x in t]
                m = [x.get("multicast", {}) for x in t]
                st = [r.get("final_status") or {} for r in rs]
                lines.append("| " + " | ".join([
                    image, str(len(rs)), str(sum(r.get("outcome") == "passed" for r in rs)),
                    "; ".join(f"{a.get('p50')}/{a.get('p90')}/{a.get('p99')}" for a in g),
                    "; ".join(f"{a.get('p50')}/{a.get('p90')}/{a.get('p99')}" for a in p),
                    _join([(a.get("host_retransmissions") or 0) + (b.get("host_retransmissions") or 0) for a, b in zip(g, p)]),
                    "; ".join(f"{_get(x, 'non', 'msgs_per_s')} ({_get(x, 'non', 'lost')})" for x in t),
                    _join([_get(x, "block2", "kib_s_median") for x in t]),
                    _join([_get(x, "block1", "kib_s_median") for x in t]),
                    "; ".join(f"{a.get('unique')}/{a.get('expected')}, {a.get('gaps')}, {a.get('duplicates')}, {a.get('reorders')}" for a in o),
                    "; ".join(f"{_get(a, 'jitter_ms', 'p50')}/{_get(a, 'jitter_ms', 'p99')}" for a in o),
                    _join([_get(a, "delivery_ms", "p99") for a in o]),
                    _join([_get(a, "ipv4", "reply_rate") for a in m]),
                    _join([_get(a, "ipv6", "reply_rate") for a in m]),
                    _join([_get(a, "ipv4", "reply_ms", "p50") for a in m]),
                    "; ".join(f"{x.get('rtx_sent')}/{x.get('rtx_recv')}/{x.get('dup')}" for x in st),
                    _join([x.get("min_heap") for x in st]),
                ]) + " |")
            failed = [(r["image"], r["round"], n) for r in runs for n, v in r.get("tests", {}).items() if not v.get("passed")]
            if failed:
                lines.append(f"\nFailed tests: {failed}")
            conf = defaultdict(list)
            for r in runs:
                for k, v in (_get(r, "tests", "conformance", "checks") or {}).items():
                    conf[k].append(v["ok"])
            if conf:
                lines.append("\nConformance checks passed (all runs): " +
                             ", ".join(f"{k} {sum(v)}/{len(v)}" for k, v in conf.items()))
        else:
            lines.append("| image | runs | pass | board GET p50/p90 ms (no rtx) | board PUT p50/p90 ms | board Block1 block ms p50/p90 (no rtx) "
                         "| requests | withheld | board rtx | spurious | first timeout s min/mean/max | doubling ratio min/max "
                         "| giveups | RFC problems |")
            lines.append("|" + "---|" * 14)
            for image, rs in by_image.items():
                sv = [r.get("server") or {} for r in rs]
                br = [r.get("board_requests") or {} for r in rs]
                lines.append("| " + " | ".join([
                    image, str(len(rs)), str(sum(r.get("outcome") == "passed" for r in rs)),
                    "; ".join(f"{_get(b, 'get', 'p50')}/{_get(b, 'get', 'p90')}" for b in br),
                    "; ".join(f"{_get(b, 'put', 'p50')}/{_get(b, 'put', 'p90')}" for b in br),
                    "; ".join(f"{_get(b, 'block', 'p50')}/{_get(b, 'block', 'p90')}" for b in br),
                    _join([x.get("requests") for x in sv]), _join([x.get("withheld") for x in sv]),
                    _join([x.get("board_retransmissions") for x in sv]), _join([x.get("spurious") for x in sv]),
                    "; ".join(f"{_get(x, 'first_timeout_s', 'min')}/{_get(x, 'first_timeout_s', 'mean')}/{_get(x, 'first_timeout_s', 'max')}" for x in sv),
                    "; ".join(f"{_get(x, 'doubling_ratio', 'min')}/{_get(x, 'doubling_ratio', 'max')}" for x in sv),
                    _join([len(r.get("board_giveups") or []) for r in rs]),
                    _join([len(x.get("problems") or []) for x in sv]),
                ]) + " |")
        lines.append("")
    return "\n".join(lines)


# --- command line --------------------------------------------------------------------------

def add_test_args(p):
    p.add_argument("--host-ip", default="10.42.0.1")
    p.add_argument("--coap-port", type=int, default=5683)
    p.add_argument("--tests", default=",".join(SERVER_TESTS), type=lambda s: [t for t in s.split(",") if t])
    p.add_argument("--latency-n", type=int, default=200)
    p.add_argument("--latency-gap-ms", type=float, default=20)
    p.add_argument("--non-n", type=int, default=500)
    p.add_argument("--non-window", type=int, default=8)
    p.add_argument("--non-payload", type=int, default=512)
    p.add_argument("--block-runs", type=int, default=3)
    p.add_argument("--szx", type=int, default=6)
    p.add_argument("--upload-kb", type=int, default=64)
    p.add_argument("--observe-s", type=float, default=120)
    p.add_argument("--obs-period-ms", type=float, default=500, help="the image's CONFIG_APP_COAP_OBS_PERIOD_MS")
    p.add_argument("--mcast-s", type=float, default=120)
    p.add_argument("--mcast-period-s", type=float, default=5)
    p.add_argument("--ipv6", action="store_true", help="also probe ff02::fd (the AP gets an IPv6 link-local address)")
    p.add_argument("--interface", default=None)
    p.add_argument("--dedup-n", type=int, default=5)
    p.add_argument("--separate-drops", type=int, nargs="*", default=[1, 2])
    p.add_argument("--drop-schedule", default="40:7=1,19=2,31=3")
    p.add_argument("--giveup-at", type=int, nargs="*", default=[100], help="request indexes whose replies are always withheld")
    p.add_argument("--rtx-tolerance-s", type=float, default=0.15)
    p.add_argument("--rtx-tolerance-rel", type=float, default=0.02)
    p.add_argument("--settle-s", type=float, default=2)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    add_test_args(run)
    run.add_argument("--mode", choices=("server", "client"), default="server")
    run.add_argument("--port", required=True, type=Path)
    run.add_argument("--channel", type=int, required=True)
    run.add_argument("--ssid", required=True)
    run.add_argument("--bssid", required=True)
    run.add_argument("--psk", default=os.environ.get("C3_AP_PSK"))
    run.add_argument("--image", action="append", required=True, help="NAME=PATH, alternated in order")
    run.add_argument("--rounds", type=int, default=3)
    run.add_argument("--swap", action="store_true")
    run.add_argument("--timeout", type=int, default=900, help="client mode: wait for APP coap client done")
    run.add_argument("--ip-timeout", type=int, default=60)
    run.add_argument("--lock-timeout", type=int, default=0)
    run.add_argument("--output", required=True, type=Path)
    client = sub.add_parser("client")
    add_test_args(client)
    client.add_argument("--board", required=True)
    serve = sub.add_parser("serve")
    add_test_args(serve)
    serve.add_argument("--seconds", type=float, default=600)
    rep = sub.add_parser("report")
    rep.add_argument("sessions", nargs="+")
    rj = sub.add_parser("rejudge")
    add_test_args(rj)
    rj.add_argument("sessions", nargs="+")
    args = parser.parse_args(argv)
    sys.path.insert(0, str(HERE))
    if args.command == "rejudge":
        for session_dir in args.sessions:
            rejudge(session_dir, args)
        return 0
    if args.command == "report":
        print(report(args.sessions))
        return 0
    if args.command == "client":
        record = run_server_tests(args, args.board)
        print(json.dumps(record, indent=1, default=str))
        return 0 if all(t.get("passed") for t in record["tests"].values()) else 1
    if args.command == "serve":
        server = HostServer(args)
        try:
            time.sleep(args.seconds)
        except KeyboardInterrupt:
            pass
        server.close()
        print(json.dumps({k: v for k, v in server.verdict().items() if k != "rows"}, indent=1))
        return 0
    if not args.psk:
        parser.error("set C3_AP_PSK")
    if not args.interface:
        parser.error("--interface is required")
    args.bssid = args.bssid.lower()
    return session(args)


if __name__ == "__main__":
    raise SystemExit(main())
