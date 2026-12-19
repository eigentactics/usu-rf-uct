# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Opt-in hostapd security profiles for a rig's primary test AP (evidence/candidates-02).

The default rig AP is a NetworkManager hotspot (capture-passive-pair.add_access_point) with
`pmf disable`. NetworkManager's AP mode cannot run WPA2/WPA3 transition or OWE, so these
profiles run one hostapd BSS on the same card, SSID, BSSID and channel instead:

  wpa3-transition-pmf  WPA-PSK, WPA-PSK-SHA256 and SAE; PMF required (ieee80211w=2)
  wpa3-sae             SAE only (H&P and H2E); PMF required
  owe                  OWE only (no transition pair); PMF required
  wpa2-hostapd         WPA-PSK and WPA-EAP on one BSS, no PMF (fixtures/candidates-03): hostapd's
                       internal EAP server (PEAP/TTLS-MSCHAPv2, a throwaway self-signed certificate
                       made per run) and internal WPS registrar (push button), plus CSA from cli()
  wpa2-plain           WPA-PSK/CCMP only, no PMF, no EAP or WPS: the default NetworkManager AP's security
                       on hostapd, for host-side beacon control (stop_ap/update_beacon) and a DTIM
                       period (C3 libpp power-save round, evidence/c3-snowball-08)

The card is taken from NetworkManager for the AP's lifetime, as owe_pair.py does for its
spare card. stop()/start() hand it back and forth so the SoftAP client phase can join the
board's SoftAP with nmcli. cli() runs hostapd_cli against this BSS for host-side actions
(SA Query, BSS transition request, broadcast deauth) on the rig's own network.
"""

from pathlib import Path
import re
import subprocess
import time

import owe_pair

PROFILES = ("wpa3-transition-pmf", "wpa3-sae", "owe", "wpa2-hostapd", "wpa2-plain")
PROCESS_TAG = "c3-security-hostapd"
CTRL_DIR = "/run/c3-security-hostapd"

KEY_MGMT = {
    "wpa3-transition-pmf": "WPA-PSK WPA-PSK-SHA256 SAE",
    "wpa3-sae": "SAE",
    "owe": "OWE",
    "wpa2-hostapd": "WPA-PSK WPA-EAP",
    "wpa2-plain": "WPA-PSK",
}
# The candidates-03 PEAP/TTLS test account (not a secret: the BSS is the rig's own isolated net).
EAP_USERS = ('"c3cand3" PEAP,TTLS\n"anonymous" PEAP,TTLS\n'
             '"c3cand3" MSCHAPV2,TTLS-MSCHAPV2 "c3cand3eap01" [2]\n')


def eap_files(directory):
    """A throwaway self-signed server certificate and the EAP user file, in the run directory."""
    key, cert, users = directory / "eap-server.key", directory / "eap-server.pem", directory / "eap-users"
    if not cert.exists():
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key),
                        "-out", str(cert), "-days", "2", "-subj", "/CN=c3-candidates-03-throwaway"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    users.write_text(EAP_USERS)
    return key, cert, users


def frequency(channel):
    return 2407 + 5 * channel


def csa_channel(home):
    """The rig AP's second channel for CSA: another rig channel (6, or 1 for the channel-6 rigs)."""
    return 1 if home == 6 else 6


def config_text(profile, interface, channel, ssid, psk, eap=None, dtim=None):
    if profile not in PROFILES:
        raise ValueError(f"unknown security profile {profile}")
    if dtim is not None and not 1 <= int(dtim) <= 10:
        raise ValueError(f"DTIM period {dtim} outside 1..10")
    lines = [
        f"# {PROCESS_TAG}: generated per run, see tools/security_ap.py",
        f"interface={interface}",
        "driver=nl80211",
        f"ctrl_interface={CTRL_DIR}",
        "hw_mode=g",
        f"channel={channel}",
        "country_code=US",
        "ieee80211n=1",
        "wmm_enabled=1",
        "beacon_int=100",
        *([f"dtim_period={int(dtim)}"] if dtim is not None else []),
        f"ssid={ssid}",
        "ignore_broadcast_ssid=0",
        "wpa=2",
        f"wpa_key_mgmt={KEY_MGMT[profile]}",
        "rsn_pairwise=CCMP",
    ]
    if profile == "wpa2-hostapd":
        if not psk or not eap:
            raise ValueError(f"{profile} needs a passphrase and EAP files")
        key, cert, users = eap
        return "\n".join(lines + [
            f"wpa_passphrase={psk}", "ieee8021x=1", "eap_server=1", f"eap_user_file={users}",
            f"ca_cert={cert}", f"server_cert={cert}", f"private_key={key}",
            "wps_state=2", "config_methods=push_button", "device_name=C3 rig AP",
        ]) + "\n"
    if profile == "wpa2-plain":
        if not psk:
            raise ValueError(f"{profile} needs a passphrase")
        return "\n".join(lines + [f"wpa_passphrase={psk}"]) + "\n"
    lines += ["group_mgmt_cipher=AES-128-CMAC", "ieee80211w=2"]
    if profile != "owe":
        if not psk:
            raise ValueError(f"{profile} needs a passphrase")
        lines += [f"wpa_passphrase={psk}", "sae_pwe=2"]
    return "\n".join(lines) + "\n"


class SecurityAP:
    """One hostapd BSS on the rig's primary card; the caller holds the interface lock."""

    def __init__(self, stack, profile, interface, channel, ssid, bssid, psk, directory, rig_error=RuntimeError,
                 dtim=None):
        self.profile, self.interface, self.channel = profile, interface, channel
        self.ssid, self.bssid, self.directory, self.rig_error = ssid, bssid.lower(), directory, rig_error
        self.conf = directory / f"{PROCESS_TAG}-{interface}.conf"
        eap = eap_files(directory) if profile == "wpa2-hostapd" else None
        self.conf.write_text(config_text(profile, interface, channel, ssid, psk, eap, dtim))
        self.pidfile = directory / f"{PROCESS_TAG}-{interface}.pid"
        self.log_path = directory / "security-hostapd.log"
        self.process = None
        self.original = owe_pair.permanent_address(interface)
        self.clear_stale()
        stack.callback(self.stop)
        self.start()

    def clear_stale(self):
        owe_pair.run("sudo", "pkill", "-f", f"[h]ostapd .*{PROCESS_TAG}-{self.interface}", check=False)
        for _ in range(20):
            if owe_pair.run("pgrep", "-f", f"[h]ostapd .*{PROCESS_TAG}-{self.interface}", check=False).returncode:
                break
            time.sleep(0.25)

    def start(self, attempts=3):
        """Bring the BSS up; NetworkManager can still hold the card just after stop(), so retry."""
        for attempt in range(attempts):
            try:
                return self._start()
            except self.rig_error:
                if attempt == attempts - 1:
                    raise
                self._kill()
                time.sleep(3)

    def _start(self):
        self._kill()  # never leave a second hostapd on the card
        state = owe_pair.run("nmcli", "-g", "GENERAL.STATE", "device", "show", self.interface).stdout.strip()
        if state.split()[0] not in {"10", "20", "30"}:
            raise self.rig_error(f"{self.interface} must be idle, found {state}")
        owe_pair.run("nmcli", "device", "set", self.interface, "managed", "no")
        owe_pair.run("sudo", "ip", "link", "set", self.interface, "down")
        owe_pair.run("sudo", "ip", "link", "set", self.interface, "address", self.bssid)
        log = self.log_path.open("a")
        offset = log.tell()  # look for this start's AP-ENABLED, not an earlier one
        self.process = subprocess.Popen(["sudo", "hostapd", "-t", "-P", str(self.pidfile), str(self.conf)],
                                        stdout=log, stderr=subprocess.STDOUT)
        log.close()
        deadline = time.monotonic() + 20
        up = False
        while not up and self.process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.5)
            info = owe_pair.run("iw", "dev", self.interface, "info", check=False).stdout
            up = ("AP-ENABLED" in self.log_path.read_text(errors="replace")[offset:]
                  and re.search(rf"(?m)^\s*addr {self.bssid}$", info) is not None
                  and re.search(r"(?m)^\s*type AP$", info) is not None)
        time.sleep(1)  # group keys go in after the BSS comes up
        if not up or self.process.poll() is not None:
            raise self.rig_error(f"{self.profile} AP did not start on {self.interface}, see {self.log_path}")

    def _kill(self):
        if self.process is None:
            return
        pid = self.pidfile.read_text().strip() if self.pidfile.exists() else None
        owe_pair.run("sudo", "kill", "-TERM", pid or str(self.process.pid), check=False)
        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            owe_pair.run("sudo", "pkill", "-KILL", "-f", f"[h]ostapd .*{PROCESS_TAG}-{self.interface}", check=False)
            self.process.wait(5)
        self.process = None

    def stop(self):
        """Stop hostapd and give the card back to NetworkManager with its own address."""
        if self.process is None:
            return
        self._kill()
        owe_pair.run("sudo", "ip", "link", "set", self.interface, "down", check=False)
        owe_pair.run("sudo", "ip", "link", "set", self.interface, "address", self.original, check=False)
        owe_pair.run("nmcli", "device", "set", self.interface, "managed", "yes", check=False)
        # Wait until NetworkManager has the card idle ("disconnected"), not merely "unavailable".
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            state = owe_pair.run("nmcli", "-g", "GENERAL.STATE", "device", "show", self.interface,
                                 check=False).stdout.strip()
            if state.split()[:1] == ["30"]:
                break
            time.sleep(0.5)

    def cli(self, *args):
        """hostapd_cli against this BSS; returns (exit status, output)."""
        result = owe_pair.run("sudo", "hostapd_cli", "-p", CTRL_DIR, "-i", self.interface, *args, check=False)
        return result.returncode, result.stdout.strip()

    def metadata(self):
        return {"profile": self.profile, "interface": self.interface, "channel": self.channel,
                "ssid": self.ssid, "bssid": self.bssid, "key_mgmt": KEY_MGMT[self.profile],
                "ieee80211w": 0 if self.profile == "wpa2-hostapd" else 2,
                "config": Path(self.conf).name}
