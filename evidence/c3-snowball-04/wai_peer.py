#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""C3 snowball 04: a scripted WAPI-PSK authenticator (AE) for one station, over a Linux AP interface.

The bench peer for targets/esp32c3/baseline/main/ble_wapi_local.c (C3_WAPI_LOCAL).

The 802.11 side is hostapd on our own card (--hostapd-conf writes its configuration): an access
point with the throwaway SSID on channel 1 (the BSSID is the card's own address), open-system
authentication. hostapd only accepts the one station named by --sta (macaddr_acl), and it carries
the WAPI-PSK information element (element 68) as raw elements in its beacons, probe responses and
association responses. A throwaway static WEP key is configured only so that hostapd sets the
Privacy capability bit, which a WAPI station requires of the BSS; no frame of the exchange uses it.
hostapd does the association and the card's acknowledgements.

WAI (ethertype 0x88B4, unencrypted data frames) does not go through hostapd's interface, which would
apply the WEP key: a monitor interface on the same card (--mon-iface) injects the AE's frames and
receives the station's, and only frames from the one station to our BSSID are looked at. As the AE
this script runs:
  - unicast key negotiation: request (subtype 8), check the response's MIC (9), confirm (10);
  - multicast key announcement (11) and a check of the station's response (12).

Key hierarchy (WAPI-PSK, as the station's libwapi computes it):
  BK    = KD-HMAC-SHA256(PSK, "preshared key expansion for authentication and key negotiation", 16)
  BKID  = KD-HMAC-SHA256(BK, MAC_AE || MAC_ASUE, 16)
  USKSA = KD-HMAC-SHA256(BK, ADDID || N_AE || N_ASUE || "pairwise key expansion ...", 96):
          UEK 0..16, UCK 16..32, MAK 32..48, KEK 48..64
  MIC   = HMAC-SHA256(MAK, ...)[:20]
  NMK is sent SMS4-OFB-encrypted under KEK, with the key announcement identifier as the IV.

No data frame is exchanged after the keys: the round needs the key exchange only.

SMS4's S-box is read from the pinned libwapi.a in $IDF_PATH (.rodata.Sbox of wapi_sms4_algo.o), so
no Espressif bytes are kept here; --self-test checks it against the published SM4 test vector.

Events go to --log as JSON lines (association changes, WAI subtypes and checks; no key material).

    python3 -I evidence/c3-snowball-04/wai_peer.py --hostapd-conf CONF --iface IF --sta MAC
    sudo hostapd -B CONF; (cap the card's TX power, 10 dBm or less)
    sudo iw phy PHY interface add MON type monitor; sudo ip link set MON up
    sudo python3 -I evidence/c3-snowball-04/wai_peer.py --iface IF --mon-iface MON --sta MAC --duration S --log LOG
"""
import argparse
import hashlib
import hmac
import json
import os
import select
import socket
import struct
import subprocess
import sys
import tempfile
import time

SSID = b"snowball04-wapi"
PSK = b"snowball04-throwaway"
CHANNEL = 1
# WAPI IE: version 1; one AKM (00-14-72-02, PSK); one unicast cipher and the multicast cipher
# (00-14-72-01, SMS4); capabilities 0; no BKIDs. 24 bytes, the length the station echoes.
WAPI_IE = bytes([68, 22, 1, 0, 1, 0, 0x00, 0x14, 0x72, 0x02, 1, 0, 0x00, 0x14, 0x72, 0x01,
                 0x00, 0x14, 0x72, 0x01, 0, 0, 0, 0])
LABEL_BK = b"preshared key expansion for authentication and key negotiation"
LABEL_USK = b"pairwise key expansion for unicast and additional keys and nonce"
WEP_KEY = "736e773034"  # throwaway; only makes hostapd set the Privacy bit (see the module text)
LLC_WAI = bytes([0xAA, 0xAA, 0x03, 0, 0, 0, 0x88, 0xB4])
RADIOTAP_TX = bytes([0, 0, 8, 0, 0, 0, 0, 0])
ANNOUNCE_ID = bytes.fromhex("5c365c365c365c365c365c365c365c36")


def mac(text):
    return bytes(int(x, 16) for x in text.split(":"))


# ---------------------------------------------------------------- crypto

def kd(key, text, length):
    """WAPI KD-HMAC-SHA256: H1 = HMAC(key, text), Hn = HMAC(key, Hn-1), truncated to length."""
    out, block = b"", text
    while len(out) < length:
        block = hmac.new(key, block, hashlib.sha256).digest()
        out += block
    return out[:length]


def mic(key, data):
    return hmac.new(key, data, hashlib.sha256).digest()[:20]


class Sms4:
    FK = (0xA3B1BAC6, 0x56AA3350, 0x677D9197, 0xB27022DC)
    CK = tuple(int.from_bytes(bytes(((4 * i + j) * 7) & 0xFF for j in range(4)), "big") for i in range(32))

    def __init__(self, sbox, key):
        self.sbox = sbox
        k = [int.from_bytes(key[4 * i:4 * i + 4], "big") ^ self.FK[i] for i in range(4)]
        self.rk = []
        for i in range(32):
            b = self.tau(k[1] ^ k[2] ^ k[3] ^ self.CK[i])
            nxt = k[0] ^ b ^ self.rotl(b, 13) ^ self.rotl(b, 23)
            self.rk.append(nxt)
            k = k[1:] + [nxt]

    @staticmethod
    def rotl(x, n):
        return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF

    def tau(self, x):
        return int.from_bytes(bytes(self.sbox[b] for b in x.to_bytes(4, "big")), "big")

    def encrypt_block(self, block):
        x = [int.from_bytes(block[4 * i:4 * i + 4], "big") for i in range(4)]
        for i in range(32):
            b = self.tau(x[1] ^ x[2] ^ x[3] ^ self.rk[i])
            x = x[1:] + [x[0] ^ b ^ self.rotl(b, 2) ^ self.rotl(b, 10) ^ self.rotl(b, 18) ^ self.rotl(b, 24)]
        return b"".join(v.to_bytes(4, "big") for v in reversed(x))

    def ofb(self, iv, data):
        out, stream = bytearray(), self.encrypt_block(iv)
        for off in range(0, len(data), 16):
            out += bytes(a ^ b for a, b in zip(data[off:off + 16], stream))
            stream = self.encrypt_block(stream)
        return bytes(out)


def load_sbox():
    idf = os.environ.get("IDF_PATH") or os.path.expanduser("~/esp/esp-idf")
    archive = os.path.join(idf, "components/esp_wifi/lib/esp32c3/libwapi.a")
    digest = hashlib.sha256(open(archive, "rb").read()).hexdigest()
    if not digest.startswith("75c66b36"):
        sys.exit(f"{archive}: sha256 {digest[:8]}, not the pinned 75c66b36")
    objcopy = next(p for p in subprocess.run(
        ["bash", "-c", "ls ~/.espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-objcopy"],
        capture_output=True, text=True).stdout.split())
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ar", "x", archive, "wapi_sms4_algo.o"], cwd=tmp, check=True)
        out = os.path.join(tmp, "sbox.bin")
        subprocess.run([objcopy, "-O", "binary", "--only-section=.rodata.Sbox",
                        os.path.join(tmp, "wapi_sms4_algo.o"), out], check=True)
        sbox = open(out, "rb").read()
    if len(sbox) != 256:
        sys.exit(f"S-box: {len(sbox)} bytes")
    return sbox


def self_test(sbox):
    """GB/T 32907-2016 example 1: key = plaintext = 0123456789abcdeffedcba9876543210."""
    v = bytes.fromhex("0123456789abcdeffedcba9876543210")
    got = Sms4(sbox, v).encrypt_block(v).hex()
    if got != "681edf34d206965e86b3e94f536e4246":
        sys.exit(f"SMS4 self-test failed: {got}")


# ---------------------------------------------------------------- hostapd and WAI


def hostapd_conf(iface, sta, accept_file):
    elements = WAPI_IE.hex()
    return "\n".join([
        f"interface={iface}", "driver=nl80211", f"ssid={SSID.decode()}",
        "hw_mode=g", f"channel={CHANNEL}", "ieee80211n=0", "wmm_enabled=0", "beacon_int=100",
        "auth_algs=1", "ignore_broadcast_ssid=0", f"wep_key0={WEP_KEY}", "wep_default_key=0", "macaddr_acl=1", f"accept_mac_file={accept_file}",
        f"vendor_elements={elements}", f"assocresp_elements={elements}", ""])


class Peer:
    def __init__(self, args, sbox):
        self.iface = args.iface
        self.sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0003))
        self.sock.bind((args.mon_iface, 0))
        self.seq = 0
        self.last_rx = None
        with open(f"/sys/class/net/{args.iface}/address") as f:
            self.bssid = mac(f.read().strip())  # hostapd's BSSID: the card's own address
        self.sta = mac(args.sta)
        self.sta_text = args.sta.lower()
        self.sbox = sbox
        self.log = open(args.log, "a", buffering=1)
        self.debug = args.debug
        self.fragment_11 = args.fragment_11
        self.t0 = time.monotonic()
        self.bk = kd(PSK, LABEL_BK, 16)
        self.bkid = kd(self.bk, self.bssid + self.sta, 16)
        self.associated = False
        self.started_at = 0.0
        self.reset()

    def reset(self):
        self.wai_seq = 0
        self.ae_chal = None
        self.usk = None
        self.state = "idle"

    def event(self, kind, **fields):
        self.log.write(json.dumps({"t": round(time.monotonic() - self.t0, 3), "event": kind, **fields}) + "\n")

    def wai(self, subtype, body, fragments=1):
        """One WAI packet; with fragments > 1, split into that many fragments of one sequence number."""
        self.wai_seq += 1
        if fragments > 1:
            size = -(-len(body) // fragments)
            parts = [body[i:i + size] for i in range(0, len(body), size)]
            for n, part in enumerate(parts):
                more = 1 if n + 1 < len(parts) else 0
                head = struct.pack(">HBBHHHBB", 1, 1, subtype, 0, 12 + len(part), self.wai_seq, n, more)
                self.tx(head + part)
            self.event("wai_tx", subtype=subtype, length=12 + len(body), fragments=len(parts))
            return
        head = struct.pack(">HBBHHHBB", 1, 1, subtype, 0, 12 + len(body), self.wai_seq, 0, 0)
        self.tx(head + body)
        self.event("wai_tx", subtype=subtype, length=12 + len(body))

    def tx(self, packet):
        self.seq = (self.seq + 1) & 0xFFF
        # Data, FromDS: A1 station, A2 BSSID, A3 source (the BSSID)
        dot11 = struct.pack("<HH", 0x0208, 0) + self.sta + self.bssid + self.bssid + struct.pack("<H", self.seq << 4)
        self.sock.send(RADIOTAP_TX + dot11 + LLC_WAI + packet)

    def start_wai(self):
        self.reset()
        self.started_at = time.monotonic()
        self.ae_chal = os.urandom(32)
        self.wai(8, bytes([0]) + self.bkid + bytes([0]) + self.bssid + self.sta + self.ae_chal)
        self.state = "sent-8"

    def on_wai(self, packet):
        if len(packet) < 12:
            return
        _, _, subtype, _, length, seq, _, _ = struct.unpack(">HBBHHHBB", packet[:12])
        body = packet[12:length]
        self.event("wai_rx", subtype=subtype, length=length, seq=seq)
        addid = self.bssid + self.sta
        mak = self.usk[32:48] if self.usk else None
        if self.debug and subtype == 9 and len(body) == 138:
            self.event("debug_ie", sta_ie=body[94:118].hex())  # the station's own IE, as it echoes it
        if subtype == 9 and self.state == "sent-8" and len(body) == 138:
            asue_chal = body[30:62]
            self.usk = kd(self.bk, addid + self.ae_chal + asue_chal + LABEL_USK, 96)
            mak = self.usk[32:48]
            checks = {"bkid_ok": body[1:17] == self.bkid, "ae_challenge_ok": body[62:94] == self.ae_chal,
                      "mic_ok": mic(mak, body[:118]) == body[118:138]}
            if not checks["mic_ok"] and self.debug:
                # our own station's frame and this round's throwaway challenge, for offline checks
                self.event("debug_9", body=body.hex(), ae_challenge=self.ae_chal.hex())
                swapped = kd(self.bk, addid + asue_chal + self.ae_chal + LABEL_USK, 96)
                checks["mic_ok_if_challenges_swapped"] = mic(swapped[32:48], body[:118]) == body[118:138]
            ok = all(checks.values())
            self.event("wai_check", subtype=9, **checks)
            if not ok:
                return
            confirm = bytes([0]) + self.bkid + bytes([0]) + addid + asue_chal + WAPI_IE
            self.wai(10, confirm + mic(mak, confirm))
            self.announce_id = ANNOUNCE_ID
            msg = (bytes([0, 0, 0]) + addid + bytes(16) + self.announce_id + bytes([16])
                   + Sms4(self.sbox, self.usk[48:64]).ofb(self.announce_id, os.urandom(16)))
            self.wai(11, msg + mic(mak, msg), fragments=self.fragment_11)
            self.state = "sent-11"
        elif subtype == 12 and self.state == "sent-11" and len(body) == 51:
            ok = body[15:31] == self.announce_id and mic(mak, body[:31]) == body[31:51]
            self.event("wai_check", subtype=12, mic_ok=ok)
            if ok:
                self.state = "done"

    def on_frame(self, frame):
        dot11 = frame[struct.unpack_from("<H", frame, 2)[0]:]
        if len(dot11) < 24 or dot11[10:16] != self.sta or dot11[4:10] != self.bssid:
            return  # only our station's frames to our BSSID are looked at
        fc, = struct.unpack_from("<H", dot11, 0)
        if (fc >> 2) & 3 == 0:
            subtype = (fc >> 4) & 15
            if subtype in (0, 2) and not fc & 0x0800:
                self.event("assoc_req")
                # a repeated request within a few seconds belongs to the same association
                if self.state == "idle" or time.monotonic() - self.started_at > 3:
                    self.wai_at = time.monotonic() + 0.3  # after hostapd's response; checked then
            elif subtype in (10, 12):
                self.event("left", deauth=subtype == 12)
                self.associated = False
                self.wai_at = None
                self.reset()
            return
        if (fc >> 2) & 3 != 2 or fc & 0x4000:
            return  # not an unprotected data frame
        key = struct.unpack_from("<H", dot11, 22)[0] >> 4
        if fc & 0x0800 and key == self.last_rx:
            return  # a retransmission we already handled
        self.last_rx = key
        payload = dot11[26:] if (fc >> 4) & 8 else dot11[24:]  # QoS data has 2 more header bytes
        if payload[:8] == LLC_WAI:
            self.on_wai(payload[8:])

    def check_association(self):
        """One query when the station's association request was seen (polling would load the card)."""
        self.associated = subprocess.run(["iw", "dev", self.iface, "station", "get", self.sta_text],
                                         capture_output=True, text=True).returncode == 0
        self.event("associated" if self.associated else "not_associated")
        if self.associated:
            self.start_wai()

    def run(self, duration):
        end = time.monotonic() + duration
        self.wai_at = None
        self.event("start", channel=CHANNEL, duration=duration)
        while (now := time.monotonic()) < end:
            if self.wai_at and now >= self.wai_at:
                self.wai_at = None
                self.check_association()
            ready, _, _ = select.select([self.sock], [], [], 0.02)
            if ready:
                self.on_frame(self.sock.recv(4096))
        self.event("stop")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--iface", help="hostapd's AP interface")
    parser.add_argument("--mon-iface", help="a monitor interface on the same card")
    parser.add_argument("--sta", help="the station's MAC (our own board)")
    parser.add_argument("--duration", type=float, default=600)
    parser.add_argument("--log")
    parser.add_argument("--hostapd-conf", help="write hostapd's configuration (and its accept file beside it) and exit")
    parser.add_argument("--debug", action="store_true", help="on a MIC mismatch, also try the challenges swapped")
    parser.add_argument("--fragment-11", type=int, default=1, metavar="N",
                        help="send the multicast key announcement (11) as N WAI fragments")
    parser.add_argument("--self-test", action="store_true", help="check SMS4 and exit")
    args = parser.parse_args(argv)
    if args.hostapd_conf:
        accept = args.hostapd_conf + ".accept"
        with open(accept, "w") as f:
            f.write(args.sta.lower() + "\n")
        with open(args.hostapd_conf, "w") as f:
            f.write(hostapd_conf(args.iface, args.sta, os.path.abspath(accept)))
        return 0
    sbox = load_sbox()
    self_test(sbox)
    if args.self_test:
        print("SMS4 self-test passed")
        return 0
    if args.duration > 3600:
        sys.exit("--duration: at most an hour (transmit only while a round runs)")
    Peer(args, sbox).run(args.duration)
    return 0


if __name__ == "__main__":
    sys.exit(main())
