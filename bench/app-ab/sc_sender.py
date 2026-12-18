#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
"""Length-encoded smartconfig senders (ESP-Touch v1, ESP-Touch v2, AirKiss) for the C3 rig.

The device decodes only the lengths (and addresses) of 802.11 data frames, so a sender is a list
of payload lengths plus a pacing. Two ways to put them on air, both on our own AP's channel:

  udp     UDP broadcasts out the AP interface (the AP sends them FromDS, encrypted with the GTK);
          the payload length is the code value
  inject  QoS data frames (protected bit set, random body) through a monitor interface on the
          AP's card, sized as the same UDP broadcast would be under CCMP: ToDS from a locally
          administered "phone" address to our own BSSID, or (--direction fromds) a synthetic copy
          of our AP's relay of it, transmitted as our own BSSID

Encoders:
  v1       ESP-Touch v1: guide codes 515..512, then the datum codes (EsptouchForAndroid layout:
           6-byte data codes, +40), CRC-8 poly 0x8c
  v2       ESP-Touch v2 as Espressif's Apache-2.0 lib-esptouch-v2-android builds it (sync 1048,
           sequence size 1071+n, sequence 128+s x3, data (index<<7)|64|bits); no AES
  airkiss  AirKiss: leading 1..4, magic, prefix, sequences (crc, index, 4 data bytes | 0x100)

Nothing here reads or stores frames; the radio rules (channel, power) belong to the caller.

    sc_sender.py --protocol v1 --ssid S --password P --bssid B --ip 10.42.0.1 \
        udp --interface IFACE --broadcast 10.42.0.255 --seconds 60
    sc_sender.py --protocol airkiss ... inject --interface MON --phone 02:..:.. --seconds 60
"""
import argparse
import os
import random
import socket
import struct
import sys
import threading
import time


def crc8(data, value=0):
    """CRC-8 as EsptouchForAndroid's and lib-esptouch-v2's CRC8 (reflected poly 0x8c, init 0)."""
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ 0x8C if value & 1 else value >> 1
    return value & 0xFF


# --- ESP-Touch v1 ------------------------------------------------------------------------------

def v1_data_code(u8, index):
    crc = crc8(bytes([u8, index & 0xFF]))
    hi = ((crc >> 4) << 4) | (u8 >> 4)
    lo = ((crc & 0xF) << 4) | (u8 & 0xF)
    # bytes: 0x00, hi, 0x01, index, 0x00, lo -> three u16 values + 40
    return [hi + 40, 0x100 + index + 40, lo + 40]


def v1_datum(ssid, password, bssid, ip):
    head = 5
    total_len = head + len(ip) + len(password) + len(ssid)
    codes = [(total_len, 0), (len(password), 1), (crc8(ssid), 2), (crc8(bssid), 3)]
    xor = 0
    for value, _ in codes:
        xor ^= value
    body = []
    for i, c in enumerate(ip):
        xor ^= c
        body.append((c, i + head))
    for i, c in enumerate(password):
        xor ^= c
        body.append((c, i + head + len(ip)))
    for i, c in enumerate(ssid):
        xor ^= c
        body.append((c, i + head + len(ip) + len(password)))
    codes = codes + [(xor, 4)] + body
    insert = head
    for i, c in enumerate(bssid):
        dc = (c, total_len + i)
        if insert >= len(codes):
            codes.append(dc)
        else:
            codes.insert(insert, dc)
        insert += 4
    out = []
    for value, index in codes:
        out += v1_data_code(value, index)
    return out


def v1_schedule(ssid, password, bssid, ip):
    """(lengths, interval_s) phases repeated: guide 2 s, data 4 s, 8 ms apart."""
    guide = [515, 514, 513, 512]
    data = v1_datum(ssid, password, bssid, ip)
    return [(guide, 0.008, 2.0), (data, 0.008, 4.0)]


# --- ESP-Touch v2 ------------------------------------------------------------------------------

def aes_cbc_pkcs5(key, data, iv=bytes(16)):
    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    padder = padding.PKCS7(128).padder()
    padded = padder.update(data) + padder.finalize()
    enc = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    return enc.update(padded) + enc.finalize()


def v2_packets(ssid, password, bssid, reserved=b"", port_mark=0, rng=None, aes_key=None, header_bssid=None):
    """lib-esptouch-v2-android's EspProvisioningParams.generate(); aes_key: security version 1
    (AES/CBC/PKCS5 over password+reserved, zero IV)."""
    rng = rng or random.Random(1)
    crypt = aes_key is not None and (len(password) > 0 or len(reserved) > 0)
    head = bytearray([len(ssid) | (0x80 if any(b >= 128 for b in ssid) else 0),
                      len(password) | (0x80 if any(b >= 128 for b in password) else 0),
                      len(reserved) | (0x80 if any(b >= 128 for b in reserved) else 0),
                      crc8(header_bssid or bssid), 1 | ((1 << 1) if crypt else 0) | ((port_mark & 3) << 3), 0])
    head[5] = crc8(head[:5])
    pwd_enc = any(b >= 128 for b in password)
    res_enc = any(b >= 128 for b in reserved)
    ssid_enc = any(b >= 128 for b in ssid)

    def pad(data, factor):
        n = factor - len(data) % factor
        return bytes(rng.randrange(127) for _ in range(n)) if n < factor else b""

    if crypt:
        pw = aes_cbc_pkcs5(aes_key, password + reserved)
        pw_factor, pw_crc = 5, True
        pw_all = pw + pad(pw, 5)
        res_all, res_factor, res_crc = b"", -1, False
    elif not pwd_enc and not res_enc:
        pw = password + reserved
        pw_factor, pw_crc = 6, False
        pw_all = pw + pad(pw, 6)
        res_all, res_factor, res_crc = b"", -1, False
    else:
        pw_factor, pw_crc = (5, True) if pwd_enc else (6, False)
        pw_all = password + pad(password, pw_factor)
        res_factor, res_crc = (5, True) if res_enc else (6, False)
        res_all = reserved + pad(reserved, res_factor)
    ssid_factor, ssid_crc = (5, True) if ssid_enc else (6, False)
    ssid_all = ssid + pad(ssid, ssid_factor)
    stream = bytes(head) + pw_all + res_all + ssid_all
    res_begin = len(head) + len(pw_all)
    ssid_begin = res_begin + len(res_all)

    packets = []
    offset, sequence, count = 0, -1, 0
    while offset < len(stream):
        if sequence == -1:
            crc_in, expect = True, 6
        elif offset < res_begin:
            crc_in, expect = pw_crc, pw_factor
        elif offset < ssid_begin:
            crc_in, expect = res_crc, res_factor
        else:
            crc_in, expect = ssid_crc, ssid_factor
        chunk = stream[offset:offset + expect]
        offset += len(chunk)
        buf = bytearray(6)
        buf[:len(chunk)] = chunk
        seq_crc = crc8(chunk)
        if expect < 6:
            buf[5] = seq_crc
        if sequence == -1:
            packets += [1048, None, 1048, None]
        else:
            packets += [128 + sequence] * 3
        tail_is_crc = not crc_in
        for i in range(7 if tail_is_crc else 8):
            bits = sum(((buf[5 - k] >> i) & 1) << k for k in range(6))
            packets.append((i << 7) | 64 | bits)
        if tail_is_crc:
            packets.append((7 << 7) | 64 | seq_crc)
        sequence += 1
        count += 1
    size = 1072 + count - 1
    return [size if p is None else p for p in packets]


def lossy(packets, rng):
    """One damaged pass for the v2 receiver's re-sync paths: about 1 in 10 data packets is lost
    (None: the transport still consumes an 802.11 sequence number, as a frame lost on air would),
    about 1 in 20 carries a different 6-bit value at the same index, and about 1 in 10 adjacent pairs
    is swapped."""
    out = []
    for p in packets:
        data = 64 <= p < 1024 and (p >> 6) & 1
        r = rng.random()
        if data and r < 0.1:
            out.append(None)
            continue
        if data and r < 0.15:
            p = (p & ~63) | rng.randrange(64)
        out.append(p)
    for i in range(0, len(out) - 1, 2):
        if rng.random() < 0.1:
            out[i], out[i + 1] = out[i + 1], out[i]
    return out


def v2_schedule(ssid, password, bssid, reserved=b"", aes_key=None, header_bssid=None, lossy_passes=False,
                sync_only=False):
    """lossy_passes: the first 10 passes alternate damaged and clean (seeded), later ones are clean;
    sync_only: only the sync and sequence-size packets."""
    packets = v2_packets(ssid, password, bssid, reserved, aes_key=aes_key, header_bssid=header_bssid)
    if sync_only:
        return [(packets[:4], 0.015, None)]
    if not lossy_passes:
        return [(packets, 0.015, None)]
    rng = random.Random(6)
    passes = []
    for i in range(10):
        passes += lossy(packets, rng) if i % 2 == 0 else packets
    return [(passes, 0.015, "first"), (packets, 0.015, None)]


# --- AirKiss -----------------------------------------------------------------------------------

def airkiss_schedule(ssid, password, random_byte=0x5A):
    leading = [1, 2, 3, 4] * 50
    total = len(ssid) + len(password) + 1
    sc = crc8(ssid)
    magic = [0x00 | ((total >> 4) & 0xF), 0x10 | (total & 0xF), 0x20 | (sc >> 4), 0x30 | (sc & 0xF)]
    if total <= 16:
        magic[0] = 0x08
    pc = crc8(bytes([len(password)]))
    prefix = [0x40 | (len(password) >> 4), 0x50 | (len(password) & 0xF), 0x60 | (pc >> 4), 0x70 | (pc & 0xF)]
    data = password + bytes([random_byte]) + ssid
    body = []
    for _ in range(15):
        body += prefix
        for idx in range(0, len(data), 4):
            part = data[idx:idx + 4]
            crc = crc8(bytes([idx // 4]) + part)
            body += [0x80 | (crc & 0x7F), 0x80 | (idx // 4)] + [0x100 | b for b in part]
    return [(leading, 0.005, None), (magic * 20, 0.005, None), (body, 0.005, None)]


# --- transports --------------------------------------------------------------------------------

class UdpTransport:
    def __init__(self, interface, broadcast, port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, interface.encode())
        self.target = (broadcast, port)

    def send(self, length):
        self.sock.sendto(b"1" * length, self.target)


def mac_bytes(text):
    return bytes(int(x, 16) for x in text.split(":"))


class InjectTransport:
    """QoS data, protected, sized as a CCMP UDP broadcast of `length` payload bytes.

    todds: the phone's frame to the AP (addr1 BSSID, addr2 phone, addr3 broadcast).
    fromds: a synthetic copy of the AP's relay of it (addr1 broadcast, addr2 BSSID, addr3 phone):
            injected, not relayed by a real AP."""
    # radiotap TX flags (field 15): NOACK. A ToDS frame is unicast to our BSSID, and the AP is this
    # same card, so nothing acknowledges it; without the flag every frame is retried.
    RADIOTAP = struct.pack("<BBHIH", 0, 0, 10, 1 << 15, 0x0008)
    OVERHEAD = 8 + 8 + 20 + 8 + 8  # CCMP header, LLC/SNAP, IPv4, UDP, MIC

    def __init__(self, interface, bssid, phone, direction="todds", todds_addr1=None, relay_bssid=None):
        self.bssid, self.phone = mac_bytes(bssid), mac_bytes(phone)
        self.addr1 = mac_bytes(todds_addr1) if todds_addr1 else self.bssid
        self.relay = mac_bytes(relay_bssid) if relay_bssid else self.bssid
        self.direction = direction
        if not self.phone[0] & 0x02 or self.phone[0] & 0x01:
            raise SystemExit("--phone must be a locally administered unicast address")
        self.sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
        self.sock.bind((interface, 0))
        self.seq = 0

    def skip(self):
        self.seq = (self.seq + 1) & 0xFFF

    def send(self, length):
        self.seq = (self.seq + 1) & 0xFFF
        if self.direction == "todds":
            addrs, flags = self.addr1 + self.phone + b"\xff" * 6, 0x41
        else:
            addrs, flags = b"\xff" * 6 + self.relay + self.phone, 0x42
        header = (bytes([0x88, flags]) + b"\x00\x00" + addrs
                  + struct.pack("<H", self.seq << 4) + b"\x00\x00")
        body = os.urandom(length + self.OVERHEAD)
        self.sock.send(self.RADIOTAP + header + body)


class Stop(Exception):
    pass


class Beacons(threading.Thread):
    """Beacons for a second BSSID of ours (snowball 06 'd' phase), every 102.4 ms through the same
    monitor interface: ESS, open, SSID, rates 1/2/5.5/11, and a DS Parameter Set naming `ds_channel`
    (the channel the scan list records), whatever channel the card is on."""

    def __init__(self, transport, bssid, ssid, ds_channel):
        super().__init__(daemon=True)
        self.transport, self.bssid, self.ssid, self.ds = transport, mac_bytes(bssid), ssid.encode(), ds_channel
        self.stop = threading.Event()
        self.sent = 0

    def frame(self, seq):
        body = (struct.pack("<QHH", int(time.monotonic() * 1e6), 100, 0x0001)
                + bytes([0, len(self.ssid)]) + self.ssid + bytes([1, 4, 0x82, 0x84, 0x8B, 0x96])
                + bytes([3, 1, self.ds]))
        header = (bytes([0x80, 0x00]) + b"\x00\x00" + b"\xff" * 6 + self.bssid + self.bssid
                  + struct.pack("<H", (seq & 0xFFF) << 4))
        return self.transport.RADIOTAP + header + body

    def run(self):
        seq = 0
        while not self.stop.wait(0.1024):
            seq += 1
            try:
                self.transport.sock.send(self.frame(seq))
                self.sent += 1
            except OSError:
                pass


def run(schedule, transport, seconds, log=sys.stderr):
    deadline = time.monotonic() + seconds
    sent = 0
    errors = 0
    next_report = time.monotonic() + 5
    first = True
    while time.monotonic() < deadline:
        for lengths, interval, phase_s in schedule:
            if phase_s == "first":  # sent on the first pass over the schedule only
                if not first:
                    continue
                phase_s = None
            phase_end = time.monotonic() + phase_s if phase_s else None
            while True:
                for length in lengths:
                    if length is None:  # lost on air: the next frame's sequence number skips one
                        getattr(transport, "skip", lambda: None)()
                        continue
                    try:
                        transport.send(length)
                        sent += 1
                    except OSError as exc:
                        errors += 1
                        if errors <= 3:
                            print(f"SENDER error {exc}", flush=True)
                    if time.monotonic() >= next_report:
                        print(f"SENDER progress sent={sent} errors={errors}", flush=True)
                        next_report += 5
                    time.sleep(interval)
                    if time.monotonic() >= deadline:
                        return sent
                if phase_end is None or time.monotonic() >= phase_end:
                    break
        first = False
    return sent


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--protocol", choices=("v1", "v2", "airkiss"), required=True)
    p.add_argument("--ssid", required=True)
    p.add_argument("--password", required=True, help="the passphrase, or @FILE to read it from FILE")
    p.add_argument("--bssid", required=True)
    p.add_argument("--ip", default="10.42.0.1", help="sender IPv4 (v1 carries it)")
    p.add_argument("--reserved", default="", help="v2 reserved data")
    p.add_argument("--aes-key", help="v2: encrypt with this 16-byte key (security version 1), or @FILE")
    p.add_argument("--lossy", action="store_true",
                   help="v2: the first 10 passes alternate damaged (drops, swaps, altered values; seeded) and clean")
    p.add_argument("--sync-only", action="store_true", help="v2: send only the sync and sequence-size packets")
    p.add_argument("--header-bssid", help="v2: put this BSSID's CRC in the header instead of --bssid's")
    p.add_argument("--no-ssid", action="store_true",
                   help="v2: leave the SSID out (as the Android app does for a visible AP); the device "
                        "finds the AP by the BSSID CRC")
    p.add_argument("--seconds", type=float, default=60)
    p.add_argument("--guide-only", action="store_true", help="v1: guide codes only (timeout/restart phase)")
    p.add_argument("--print", action="store_true", help="print the length sequence and exit")
    sub = p.add_subparsers(dest="transport")
    u = sub.add_parser("udp")
    u.add_argument("--interface", required=True)
    u.add_argument("--broadcast", required=True)
    u.add_argument("--port", type=int, default=7001)
    i = sub.add_parser("inject")
    i.add_argument("--interface", required=True)
    i.add_argument("--phone", required=True)
    i.add_argument("--direction", choices=("todds", "fromds"), default="todds",
                   help="fromds: synthetic AP relay frames from our own BSSID")
    i.add_argument("--relay-bssid", help="fromds: transmitter/BSSID other than --bssid (a second BSSID of ours)")
    i.add_argument("--beacon-ssid", help="with --relay-bssid: also beacon as that BSSID with this SSID")
    i.add_argument("--beacon-ds", type=int, default=5, help="DS Parameter Set channel in those beacons")
    i.add_argument("--todds-addr1", help="diagnostic: ToDS receiver address other than --bssid (locally administered)")
    a = p.parse_args()
    password = open(a.password[1:]).read().strip() if a.password.startswith("@") else a.password
    ssid, pwd, bssid = a.ssid.encode(), password.encode(), mac_bytes(a.bssid)
    if a.protocol == "v1":
        schedule = v1_schedule(ssid, pwd, bssid, socket.inet_aton(a.ip))
        if a.guide_only:
            schedule = [(schedule[0][0], schedule[0][1], None)]
    elif a.protocol == "v2":
        key = None
        if a.aes_key:
            key = (open(a.aes_key[1:]).read().strip() if a.aes_key.startswith("@") else a.aes_key).encode()
            if len(key) != 16:
                raise SystemExit("--aes-key must be 16 bytes")
        schedule = v2_schedule(b"" if a.no_ssid else ssid, pwd, bssid, a.reserved.encode(), key,
                               mac_bytes(a.header_bssid) if a.header_bssid else None, a.lossy, a.sync_only)
    else:
        schedule = airkiss_schedule(ssid, pwd)
    if a.print or not a.transport:
        for lengths, interval, phase in schedule:
            print(f"phase interval={interval} seconds={phase} n={len(lengths)}: {lengths[:64]}")
        return
    transport = (UdpTransport(a.interface, a.broadcast, a.port) if a.transport == "udp"
                 else InjectTransport(a.interface, a.bssid, a.phone, a.direction, a.todds_addr1,
                                      a.relay_bssid))
    beacons = None
    if a.transport == "inject" and a.beacon_ssid and a.relay_bssid:
        beacons = Beacons(transport, a.relay_bssid, a.beacon_ssid, a.beacon_ds)
        beacons.start()
    import signal
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(Stop()))
    try:
        sent = run(schedule, transport, a.seconds)
    except Stop:
        sent = "terminated"
    if beacons:
        beacons.stop.set()
    print(f"SENDER {a.protocol} {a.transport} sent={sent}" + (f" beacons={beacons.sent}" if beacons else ""),
          flush=True)


if __name__ == "__main__":
    main()
