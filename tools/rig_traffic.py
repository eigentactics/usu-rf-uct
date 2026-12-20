#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Host-to-board data for the A-MPDU workload (fixtures/candidates-02; tools/capture-passive-pair.py HostActions); run under sudo.

Sends ordinary Ethernet frames (local experimental EtherType 0x88b5) from the rig AP's own
interface to the board, which is associated to that AP, so the AP's mac80211 stack sends
QoS data to the board and negotiates a block-ack session as it would for any client. Nothing
is injected: the frames go through the AP's normal data path, on the rig's channel and SSID.

    sudo python3 -I tools/rig_traffic.py send IFACE BOARD_MAC SECONDS [--rate N] [--size N]
    sudo python3 -I tools/rig_traffic.py delba IFACE BOARD_MAC     # tear down the AP's TX BA, TID 0
    sudo python3 -I tools/rig_traffic.py agg IFACE BOARD_MAC       # print the station's agg_status
"""
import argparse
from pathlib import Path
import socket
import sys
import time

ETHERTYPE = 0x88B5


def mac_bytes(text):
    return bytes.fromhex(text.replace(":", ""))


def arp_request(own):
    """A broadcast ARP who-has between two link-local addresses nobody on the rig network uses."""
    return (bytes.fromhex("0001" "0800" "06" "04" "0001") + mac_bytes(own) + bytes([169, 254, 67, 1])
            + bytes(6) + bytes([169, 254, 67, 2]))


def send(interface, peer, seconds, rate, size, arp=False):
    sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
    sock.bind((interface, 0))
    # Never block: when the AP stops its queue to a dozing station a blocking send stalls the whole
    # helper (a 1 s send once ran past capture-passive-pair's 30 s limit). A full queue is a drop,
    # counted in errors, and the loop keeps to its deadline.
    sock.setblocking(False)
    own = Path(f"/sys/class/net/{interface}/address").read_text().strip()
    if arp:
        frame = mac_bytes(peer) + mac_bytes(own) + (0x0806).to_bytes(2, "big") + arp_request(own)
        size = len(frame) - 14
    header = mac_bytes(peer) + mac_bytes(own) + ETHERTYPE.to_bytes(2, "big")
    sent = errors = 0
    start = time.monotonic()
    while (elapsed := time.monotonic() - start) < seconds:
        if sent < elapsed * rate:
            payload = b"c3-candidates-02 " + sent.to_bytes(4, "big")
            try:
                sock.send(frame if arp else header + payload.ljust(size, b"\0"))
                sent += 1
            except OSError:
                errors += 1
                time.sleep(0.005)
        else:
            time.sleep(0.001)
    print(f"sent={sent} errors={errors} seconds={seconds}")


def station_dir(interface, peer):
    phy = Path(f"/sys/class/net/{interface}/phy80211").resolve().name
    return Path(f"/sys/kernel/debug/ieee80211/{phy}/netdev:{interface}/stations/{peer.lower()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("send", "delba", "agg"))
    parser.add_argument("interface")
    parser.add_argument("peer")
    parser.add_argument("seconds", nargs="?", type=float, default=4)
    parser.add_argument("--rate", type=float, default=300, help="frames per second")
    parser.add_argument("--size", type=int, default=1000, help="payload bytes")
    parser.add_argument("--arp", action="store_true", help="send ARP requests (EtherType 0x0806) instead")
    args = parser.parse_args()
    if args.action == "send":
        send(args.interface, args.peer, min(args.seconds, 10), min(args.rate, 1000), min(args.size, 1400), args.arp)
        return 0
    agg = station_dir(args.interface, args.peer) / "agg_status"
    if args.action == "delba":
        agg.write_text("tx stop 0\n")
    print(agg.read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
