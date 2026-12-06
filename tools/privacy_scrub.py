#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Rewrite private values in a tree to placeholders (in place). Run privacy_check.py after.

usage: tools/privacy_scrub.py ROOT [--dry-run]

Mechanical replacements only:
  deny-listed host / person / place words -> their placeholder ($BUILD_HOST, the owner, ...)
  /home/<user>/esp/esp-idf                 -> $IDF_PATH
  /home/<user>/.espressif                  -> $HOME/.espressif
  /home/<user>/...                         -> $HOME/...
  e-mail addresses                         -> user@example.com
  global MAC addresses                     -> 02:00:00:00:NN:NN (numbered per run; not derived
                                              from the original, so not reversible)
  private IPv4 outside placeholder ranges  -> 10.0.K.<last octet> (one K per original /24)
  /dev/serial/by-id/<name>                 -> /dev/serial/by-id/<your-board>
Credentials, SSIDs, captures and location words need a human edit; the checker lists them.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import privacy_rules as R  # noqa: E402

SKIP_DIRS = {".git"}
macs, nets = {}, {}


def sub_mac(m):
    t = m.group(0)
    if R.mac_ok(t):
        return t
    key = t.lower().replace("-", ":")
    if key not in macs:
        n = len(macs) + 1
        macs[key] = f"02:00:00:00:{n >> 8:02x}:{n & 0xff:02x}"
    sep = "-" if "-" in t else ":"
    out = macs[key].replace(":", sep)
    return out.upper() if t.isupper() else out


def sub_ip(m):
    if not R.ip_flag(m):
        return m.group(0)
    net = ".".join(m.groups()[:3])
    if net not in nets:
        nets[net] = len(nets) + 1
    return f"10.0.{nets[net]}.{m.group(4)}"


def sub_email(m):
    dom = m.group(1).lower()
    if dom in R.EMAIL_OK_DOMAINS or m.group(0).lower() in R.EMAIL_OK_FULL:
        return m.group(0)
    if re.search(r"\.(?:c|h|py|S|o|a|elf|json|md|txt|cmake)$", dom):
        return m.group(0)
    return "user@example.com"


def scrub(text):
    keep = {}
    for i, k in enumerate((R.OWNER_COPYRIGHT, R.OWNER_SPDX, R.OWNER_REUSE)):
        token = f"\0OWNER{i}\0"
        keep[token] = k
        text = text.replace(k, token)
    text = _scrub(text)
    for token, k in keep.items():
        text = text.replace(token, k)
    return text


def _scrub(text):
    out = []
    for line in text.split("\n"):
        hits = sorted(R.deny_hits(line), key=lambda h: (h[0], -(h[1] - h[0])))
        if hits:
            buf, pos = [], 0
            for s, e, _, ph in hits:
                if s < pos:
                    continue
                buf += [line[pos:s], ph]
                pos = e
            line = "".join(buf) + line[pos:]
        out.append(line)
    text = "\n".join(out)
    text = re.sub(r"/home/[A-Za-z_][\w.-]*/esp/esp-idf", "$IDF_PATH", text)
    text = re.sub(r"/home/[A-Za-z_][\w.-]*/\.espressif", "$HOME/.espressif", text)
    text = re.sub(r"/home/(?!<)[A-Za-z_][\w.-]*", "$HOME", text)
    text = R.EMAIL.sub(sub_email, text)
    text = R.MAC.sub(sub_mac, text)
    text = R.IFNAME_MAC.sub(lambda m: m.group(1) + sub_mac(R.MAC.match(":".join(m.group(2)[i:i + 2] for i in range(0, 12, 2)))).replace(":", ""), text)
    text = R.IPV4.sub(sub_ip, text)
    text = R.SERIAL_ID.sub("/dev/serial/by-id/<your-board>", text)
    return text


def main(argv):
    root = Path(argv[0]).resolve()
    dry = "--dry-run" in argv
    changed = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            p = Path(dp) / f
            if p.is_symlink() or (p.parent.name == "tools" and f.startswith("privacy_")):
                continue
            data = p.read_bytes()
            if b"\0" in data[:65536]:
                continue
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                continue
            new = scrub(text)
            if new != text:
                changed += 1
                if not dry:
                    p.write_text(new)
    print(f"privacy_scrub: {changed} file(s) {'would change' if dry else 'changed'}; "
          f"{len(macs)} MAC(s), {len(nets)} /24 network(s) remapped")


if __name__ == "__main__":
    main(sys.argv[1:])
