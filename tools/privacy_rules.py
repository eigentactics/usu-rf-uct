# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shared rules for tools/privacy_check.py and tools/privacy_scrub.py.

The repository must not carry personal or site-specific data from the lab it was
developed in. Categories:

  DENY-TOKEN   names of the lab's machines, people and places. Stored only as salted
               SHA-256 digests of lower-cased words and word pairs, so this file does not
               itself publish them. Add terms with `privacy_check.py --hash TERM`.
  HOME-PATH    /home/<user>/ and /Users/<user>/ paths
  EMAIL        e-mail addresses outside documentation domains
  MAC          globally unique unicast MAC addresses. Locally administered, multicast,
               all-zero and all-ones addresses are allowed (the project's test BSSIDs are
               locally administered, e.g. 02:43:33:50:52:01).
  PRIVATE-IP   RFC 1918 addresses outside the placeholder ranges: 10.0.0.0/16 (placeholder
               space used in this tree), 192.168.4.0/24 (ESP-IDF SoftAP default) and
               10.42.0.0/24 (NetworkManager hotspot default)
  SERIAL-ID    /dev/serial/by-id/ names (they embed board serial numbers / MACs)
  CREDENTIAL   PSK, password, token or key assignments with a literal value, raw private
               keys and API-token shapes
  RADIO-CAPTURE  over-the-air captures printed as text (frame_hex= beacon dumps, BSS
               listings), which carry third parties' SSIDs and BSSIDs
  LOCATION     home-layout and location words (upstairs, downstairs, house, PV site,
               coordinates, ...)
  GITHUB-USER  github.com/<account> URLs outside an allow-list of upstream projects

The owner's public copyright line (OWNER_COPYRIGHT below) is the one exception built in:
that exact text is allowed wherever it appears whole (licence, NOTICE, SPDX headers); the
name or address anywhere else is still a finding.

Allowed exceptions live in tools/privacy_allow.txt (path glob, category, line regex,
reason) and must be justified one by one.
"""
import hashlib
import ipaddress
import re

SALT = b"usu-rf-uct/privacy/v1:"

# category, digest (first 128 bits), placeholder used by privacy_scrub.py
DENY_TOKENS = {
    "b76cff4fc5d2235de90087fda2509648": ("host", "$DEV_HOST"),
    "37b1884fb883dd1aaf67cd7da2974ab8": ("host", "$BUILD_HOST"),
    "0999d744aa914ec795900538896d8011": ("host", "$BUILD_HOST_2"),
    "fea7cb92ccb9de127df0a10de0752df5": ("host", "$RIG_HOST"),
    "c44b3d9229bf101cca3aa685054cebca": ("host", "$RIG_HOST_2"),
    "7a28094d7f4b012a4fd80bb9062fa8f5": ("host", "$RIG_HOST_3"),
    "7f4f63775deaa2355a4f8597e1d0fdec": ("host", "$HOST_4"),
    "fdf66d4c4100f6b27c6400def33bed61": ("host", "$DEV_HOST"),
    "4453c222fc22b03a52bc20f7484a7eae": ("person", "the owner"),
    "caeda87ab3197f822ed0f1cec5d259d3": ("person", "the owner"),
    "2134907891a9b68f785ec96538333c94": ("person", "the owner"),
    "c397f9543bcd0a721a67293735c14ca2": ("person", "<someone>"),
    "8552f9ffa4fa4481a02c0969a73511d2": ("place", "<place>"),
    "77d4178cabc095be66f17f09ccf0acff": ("place", "<place>"),
    "d7aacb042cb698bf588c9bafdfa06c8a": ("place", "<place>"),
    "fa60d966dd5389ba3c0cad71196fe2f9": ("place", "<place>"),
    "8df975419a8720927fada3fa438cb0c3": ("place", "<place>"),
    "5b2f54d175617234ce6c1a094d44eb02": ("place", "<place>"),
    "5209cce64e2d95122b58a4da0c6cb371": ("place", "<place>"),
    "52d276bae4c34b7e19c27732bd1d3d6c": ("place", "<place>"),
    "6657ba6b44156e295ef1836c6b31b803": ("place", "<place>"),
    "ec802ea309427d7ab412fd46aa6e8895": ("place", "<place>"),
    "a02a6d568fca7a63c4d3b8b5f6797885": ("place", "<place>"),
    "d43c2eabe07e65284eb47429b34b7eb1": ("place", "<place>"),
}


OWNER_COPYRIGHT = "Copyright (C) 2026 Bethany Long <bethanylong.x90@gmail.com>"
OWNER_SPDX = "SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>"
# the same line in REUSE.toml's TOML form
OWNER_REUSE = 'SPDX-FileCopyrightText = "2026 Bethany Long <bethanylong.x90@gmail.com>"'


def digest(term):
    return hashlib.sha256(SALT + term.lower().encode()).hexdigest()[:32]


WORD = re.compile(r"[A-Za-z][A-Za-z0-9]*")
HOME_PATH = re.compile(r"/(?:home|Users)/(?!<)[A-Za-z_][A-Za-z0-9_.-]*")
EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b")
EMAIL_OK_DOMAINS = {"example.com", "example.org", "example.net", "anthropic.com", "espressif.com",
                    "users.noreply.github.com"}
EMAIL_OK_FULL = {"noreply@anthropic.com"}
MAC = re.compile(r"(?<![0-9A-Fa-f:])([0-9A-Fa-f]{2})((?:[:-][0-9A-Fa-f]{2}){5})(?![0-9A-Fa-f:])")
# "index:MAC" lists such as macs=0:aa:bb:cc:dd:ee:ff,1:... (the plain MAC rule skips colon runs)
INDEXED_MAC = re.compile(r"(?<=[=,\s])\d{1,2}:([0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5})(?![0-9A-Fa-f:])")
IFNAME_MAC = re.compile(r"\b(wlx|enx)([0-9a-f]{12})\b")   # predictable interface names embed the MAC
IPV4 = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d.]|\.\d)")
IP_OK_NETS = [ipaddress.ip_network(n) for n in ("10.0.0.0/16", "192.168.4.0/24", "10.42.0.0/24")]
# A name with a {placeholder} is a format template (no serial in it); leave it whole.
SERIAL_ID = re.compile(r"/dev/serial/by-id/(?![<$*{]|\"|'|\)|\s|$)(?![^\s\"'`)\]]*\{)[^\s\"'`)\]}]+")
SERIAL_NAME = re.compile(r"usb-Espressif_[A-Za-z_]*?_[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}")
CRED_ASSIGN = re.compile(
    r"(?i)\b([A-Z0-9_]*(?:psk|passw(?:or)?d|passphrase|secret|api[_-]?key|hmac[_-]?key|bindkey|"
    r"aes[_-]?key|enc(?:ryption)?[_-]?key|ota[_-]?token)[A-Z0-9_]*)\b[\"']?\s*(?:[:=]|\?=)\s*([\"']?)([^\s\"',;)}\]]{6,})")
CRED_OK_VALUE = re.compile(
    r"^(?:\$|<|\{|%|\(|\[|None|True|False|null|NULL|nullptr|getenv|os\.|args?\.|self\.|cfg\.|config\.|"
    r"opts\.|env|ENV|CONFIG_|EXAMPLE_|sys\.|str\(|json|wifi_|esp_|WIFI_|ESP_|g_|s_|p_|ap_|sta_|conf|"
    r"param|psk_?|pass_?|secret_?|key_?|pmk|PMK|ctx|cand|rig|job|int\(|len\(|bytes|b\"|b'|f\"|f'|"
    r"sizeof|strlen|memcpy|strncpy|strcpy|fake|example|placeholder|test-only|generated|random|"
    r"secrets\.|token_|uuid|lab_psk|LAB_|\w+\(|\w+\.\w+|\w+\[)")
CRED_RAW = re.compile(r"BEGIN [A-Z ]*PRIVATE KEY|\bsk-[A-Za-z0-9_-]{20,}|\bAIza[0-9A-Za-z_-]{30,}|"
                      r"\bghp_[A-Za-z0-9]{30,}|\bxox[bp]-[A-Za-z0-9-]+")
RADIO_CAPTURE = re.compile(r"frame_hex=|\bBSS [0-9a-f]{2}:[0-9a-f]{2}:|\bbeacon_hex=")
LOCATION = re.compile(
    r"(?i)\b(?:upstairs|downstairs|bedroom|garage|backyard|driveway|basement|attic|living room|"
    r"PV site|pv-site|solar site|side of the house|the house|my house|our house|neighbou?rs?'|"
    r"neighbou?r(?:ing|s)? (?:AP|APs|network|networks|house|wifi|Wi-Fi)|property line|HOA|"
    r"latitude|longitude|GNSS|NMEA)\b|\$G[PN](?:GGA|RMC)|"
    r"\b-?[1-8]?\d\.\d{4,}\s*,\s*-?1?\d{1,2}\.\d{4,}\b")
GITHUB_USER = re.compile(r"github\.com[/:]([A-Za-z0-9-]+)")
GITHUB_OK = {"espressif", "unicorn-engine", "anthropics", "torvalds", "qemu", "hathach", "raspberrypi",
             "ARM-software", "SiliconLabs", "openthread", "apache", "python", "astral-sh", "jcmvbkbc",
             "Ebiroll", "zephyrproject-rtos", "esp-rs", "espressif-oss", "features", "orgs", "settings",
             "TODO"}

CATEGORIES = ("DENY-TOKEN", "HOME-PATH", "EMAIL", "MAC", "PRIVATE-IP", "SERIAL-ID", "CREDENTIAL",
              "RADIO-CAPTURE", "LOCATION", "GITHUB-USER")


def mac_ok(text):
    first = int(text[:2], 16)
    norm = text.lower().replace("-", ":")
    if norm in ("ff:ff:ff:ff:ff:ff", "00:00:00:00:00:00"):
        return True
    if first & 0x03:      # multicast or locally administered
        return True
    if norm.startswith("00:00:5e:00:53:"):     # RFC 7042 documentation range
        return True
    return False


def ip_flag(m):
    try:
        ip = ipaddress.ip_address(".".join(m.groups()))
    except ValueError:
        return False
    if not ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_unspecified:
        return False
    if not (ip in ipaddress.ip_network("10.0.0.0/8") or ip in ipaddress.ip_network("172.16.0.0/12")
            or ip in ipaddress.ip_network("192.168.0.0/16")):
        return False
    return not any(ip in n for n in IP_OK_NETS)


def deny_hits(line):
    """(start, end, category, placeholder) of every deny-listed word or word pair."""
    words = list(WORD.finditer(line))
    out = []
    for i, w in enumerate(words):
        d = digest(w.group(0))
        if d in DENY_TOKENS:
            out.append((w.start(), w.end(), *DENY_TOKENS[d]))
        if i + 1 < len(words) and line[w.end():words[i + 1].start()] in (" ", "_", "-", "."):
            d2 = digest(w.group(0) + " " + words[i + 1].group(0))
            if d2 in DENY_TOKENS:
                out.append((w.start(), words[i + 1].end(), *DENY_TOKENS[d2]))
    return out


def line_findings(line):
    """Yield (category, matched text) for one line of text."""
    line = line.replace(OWNER_COPYRIGHT, "").replace(OWNER_SPDX, "").replace(OWNER_REUSE, "")
    for s, e, cat, _ in deny_hits(line):
        yield "DENY-TOKEN", f"{cat}:{line[s:e][:2]}***"
    for m in HOME_PATH.finditer(line):
        yield "HOME-PATH", m.group(0)[:7] + "***"
    for m in EMAIL.finditer(line):
        dom = m.group(1).lower()
        if dom in EMAIL_OK_DOMAINS or m.group(0).lower() in EMAIL_OK_FULL:
            continue
        if re.search(r"\.(?:c|h|py|S|o|a|elf|json|md|txt|cmake)$", dom):
            continue    # symbol@file references, not addresses
        yield "EMAIL", m.group(0)[:2] + "***@" + dom
    for m in MAC.finditer(line):
        if not mac_ok(m.group(0)):
            yield "MAC", m.group(0)[:8] + ":xx:xx:xx"
    for m in INDEXED_MAC.finditer(line):
        if not mac_ok(m.group(1)):
            yield "MAC", m.group(1)[:8] + ":xx:xx:xx"
    for m in IFNAME_MAC.finditer(line):
        mac = ":".join(m.group(2)[i:i + 2] for i in range(0, 12, 2))
        if not mac_ok(mac):
            yield "MAC", m.group(1) + m.group(2)[:6] + "xxxxxx"
    for m in IPV4.finditer(line):
        if ip_flag(m):
            yield "PRIVATE-IP", ".".join(m.groups()[:2]) + ".x.x"
    for m in SERIAL_ID.finditer(line):
        yield "SERIAL-ID", "/dev/serial/by-id/***"
    for m in SERIAL_NAME.finditer(line):
        yield "SERIAL-ID", "usb-Espressif_***"
    for m in CRED_ASSIGN.finditer(line):
        val = m.group(3)
        if not m.group(2) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*|0x[0-9A-Fa-f]+|\d+|.*[()\[\].>-].*", val):
            continue    # unquoted identifier, number or expression: code, not a secret
        if not CRED_OK_VALUE.match(val):
            yield "CREDENTIAL", m.group(1)[:24] + "=" + m.group(3)[:2] + "******"
    for m in CRED_RAW.finditer(line):
        yield "CREDENTIAL", "raw:" + m.group(0)[:4] + "******"
    if RADIO_CAPTURE.search(line):
        yield "RADIO-CAPTURE", ""
    for m in LOCATION.finditer(line):
        yield "LOCATION", m.group(0)[:20]
    for m in GITHUB_USER.finditer(line):
        if m.group(1) not in GITHUB_OK:
            yield "GITHUB-USER", m.group(1)[:2] + "***"
