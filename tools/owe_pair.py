# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Run an OWE-transition AP pair with hostapd on a rig's spare AP card.

Two BSSes share one card and channel:

- an open BSS whose beacons carry an OWE transition element naming the OWE BSS;
- a hidden OWE BSS (ignore_broadcast_ssid=1, wpa_key_mgmt=OWE, ieee80211w=2) whose
  transition element (hostapd's owe_transition_ifname) names the open BSS.

hostapd v2.10 writes the transition element as BSSID + SSID only. The open BSS
carries its element through vendor_elements instead, with the optional operating
class and channel (81, the rig channel) appended, so the station's OWE channel
handling (scan_parse_owe_opclass_chan's two-byte remainder and scan_add_owe_channel)
sees a real element of that form. The hidden BSS keeps hostapd's own element, so
both the absent and the valid band-info forms are on the air in every run.

The card is taken from NetworkManager for the stack's lifetime under the same
kind of advisory interface lock capture-passive-pair.py uses for the primary AP;
hostapd, its secondary interface, the card's MAC address and NM management are
restored on the ExitStack. start() first clears anything a killed run left.
"""

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import subprocess
import time

OWE_OUI = bytes.fromhex("506f9a1c")
SECONDARY = "c3-owe-hidden"   # fixed name so a killed run's interface can be found again
PROCESS_TAG = "c3-owe-hostapd"
# NetworkManager otherwise adopts hostapd's new secondary interface, hands it to its own
# wpa_supplicant and takes it down before hostapd can install the OWE BSS's group keys
# ("set_key failed; err=-67"). A runtime (tmpfs) conf.d entry keeps NM off that name only.
NM_RUNTIME_CONF = Path("/run/NetworkManager/conf.d/90-c3-owe.conf")


def run(*args, check=True):
    return subprocess.run(args, check=check, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def transition_element(bssid, ssid, opclass=None, channel=None):
    """Vendor element 221 for the OWE transition IE, as hex for vendor_elements."""
    body = OWE_OUI + bytes.fromhex(bssid.replace(":", "")) + bytes([len(ssid)]) + ssid.encode()
    if opclass is not None:
        body += bytes([opclass, channel])
    return (bytes([221, len(body)]) + body).hex()


def config_text(interface, channel, pair):
    open_bss, owe_bss = pair["open"], pair["owe"]
    element = transition_element(owe_bss["bssid"], owe_bss["ssid"], 81, channel)
    return "\n".join([
        f"# {PROCESS_TAG}: generated per run, see tools/owe_pair.py",
        f"interface={interface}",
        "driver=nl80211",
        "hw_mode=g",
        f"channel={channel}",
        "country_code=US",
        "ieee80211n=1",
        "beacon_int=100",
        f"ssid={open_bss['ssid']}",
        "ignore_broadcast_ssid=0",
        f"vendor_elements={element}",
        "",
        f"bss={SECONDARY}",
        f"bssid={owe_bss['bssid']}",
        f"ssid={owe_bss['ssid']}",
        "ignore_broadcast_ssid=1",
        "wpa=2",
        "wpa_key_mgmt=OWE",
        "rsn_pairwise=CCMP",
        "ieee80211w=2",
        f"owe_transition_ifname={interface}",
        "",
    ])


def permanent_address(interface):
    text = run("ip", "link", "show", interface).stdout
    match = re.search(r"permaddr ([0-9a-f:]{17})", text) or re.search(r"link/ether ([0-9a-f:]{17})", text)
    return match[1]


def tagged_hostapd_pids(tag, interface, proc=Path("/proc")):
    """PIDs of hostapd processes whose command line names this tag and interface (read-only, from /proc).

    Never a pattern kill (rig rule: kill only verified exact PIDs): callers signal these PIDs one by
    one with kill_hostapd_pid, which checks the command line again."""
    want = f"{tag}-{interface}".encode()
    pids = []
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            argv = (entry / "cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        if argv and Path(argv[0].decode(errors="replace")).name == "hostapd" and any(want in a for a in argv[1:]):
            pids.append(int(entry.name))
    return sorted(pids)


def kill_hostapd_pid(pid, tag, interface, signal="TERM", proc=Path("/proc")):
    """Signal one exact PID, only if it is still our tagged hostapd. Returns whether it was signalled."""
    if int(pid) not in tagged_hostapd_pids(tag, interface, proc):
        return False
    run("sudo", "kill", f"-{signal}", str(int(pid)), check=False)
    return True


def clear_tagged_hostapd(tag, interface, proc=Path("/proc")):
    """Stop what a killed run left of our hostapd on this interface: TERM, then KILL, each by exact PID."""
    for signal in ("TERM", "KILL"):
        pids = tagged_hostapd_pids(tag, interface, proc)
        for pid in pids:
            kill_hostapd_pid(pid, tag, interface, signal, proc)
        for _ in range(20):
            if not tagged_hostapd_pids(tag, interface, proc):
                return
            time.sleep(0.25)
    if tagged_hostapd_pids(tag, interface, proc):
        raise RuntimeError(f"a stale {tag} hostapd on {interface} survived TERM and KILL")


def clear_stale(interface):
    """Remove what a killed run left: our hostapd, its secondary BSS interface and a changed MAC."""
    clear_tagged_hostapd(PROCESS_TAG, interface)
    if Path(f"/sys/class/net/{SECONDARY}").exists():
        run("sudo", "iw", "dev", SECONDARY, "del", check=False)
    if NM_RUNTIME_CONF.exists():
        unmanage_secondary(False)
    original = permanent_address(interface)
    if Path(f"/sys/class/net/{interface}/address").read_text().strip() != original:
        run("sudo", "ip", "link", "set", interface, "down")
        run("sudo", "ip", "link", "set", interface, "address", original)
    if run("nmcli", "-g", "GENERAL.STATE", "device", "show", interface).stdout.split()[0] == "10":
        run("nmcli", "device", "set", interface, "managed", "yes")
        time.sleep(2)


def unmanage_secondary(enable):
    if enable:
        run("sudo", "mkdir", "-p", str(NM_RUNTIME_CONF.parent))
        subprocess.run(["sudo", "tee", str(NM_RUNTIME_CONF)], check=True, stdout=subprocess.DEVNULL, text=True,
                       input=f"[keyfile]\nunmanaged-devices=interface-name:{SECONDARY}\n")
    else:
        run("sudo", "rm", "-f", str(NM_RUNTIME_CONF), check=False)
    run("sudo", "nmcli", "general", "reload", "conf", check=enable)


def interface_info():
    return run("iw", "dev").stdout


def start(stack, interface, channel, pair, directory, rig_error=RuntimeError, timeout=20):
    """Start the pair for the stack's lifetime; the caller holds the interface lock.

    pair = {"open": {"ssid", "bssid"}, "owe": {"ssid", "bssid"}}. Returns a metadata dict.
    """
    clear_stale(interface)
    state = run("nmcli", "-g", "GENERAL.STATE", "device", "show", interface).stdout.strip()
    if state.split()[0] not in {"20", "30"}:
        raise rig_error(f"OWE AP card {interface} must be idle, found {state}")
    original = permanent_address(interface)
    stack.callback(unmanage_secondary, False)
    unmanage_secondary(True)
    stack.callback(run, "nmcli", "device", "set", interface, "managed", "yes", check=False)
    run("nmcli", "device", "set", interface, "managed", "no")
    stack.callback(run, "sudo", "ip", "link", "set", interface, "address", original, check=False)
    stack.callback(run, "sudo", "ip", "link", "set", interface, "down", check=False)
    run("sudo", "ip", "link", "set", interface, "down")
    run("sudo", "ip", "link", "set", interface, "address", pair["open"]["bssid"])

    conf = directory / f"{PROCESS_TAG}-{interface}.conf"
    conf.write_text(config_text(interface, channel, pair))
    pidfile = directory / f"{PROCESS_TAG}-{interface}.pid"
    log_path = directory / "owe-hostapd.log"
    log = log_path.open("w")
    stack.callback(log.close)
    process = subprocess.Popen(["sudo", "hostapd", "-t", "-P", str(pidfile), str(conf)],
                               stdout=log, stderr=subprocess.STDOUT)

    def stop():
        pid = pidfile.read_text().strip() if pidfile.exists() else None
        run("sudo", "kill", "-TERM", pid or str(process.pid), check=False)
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            for stale in tagged_hostapd_pids(PROCESS_TAG, interface):
                kill_hostapd_pid(stale, PROCESS_TAG, interface, "KILL")
            process.wait(5)
        if Path(f"/sys/class/net/{SECONDARY}").exists():
            run("sudo", "iw", "dev", SECONDARY, "del", check=False)
    stack.callback(stop)

    def beaconing():
        """Addresses of AP interfaces on the channel, once hostapd reports the BSSes enabled."""
        found = set()
        for block in interface_info().split("Interface ")[1:]:
            address = re.search(r"^\s*addr ([0-9a-f:]{17})$", block, re.M)
            if (address and re.search(r"^\s*type AP$", block, re.M)
                    and re.search(rf"^\s*channel {channel} \(", block, re.M)):
                found.add(address[1])
        return found

    wanted = {pair["open"]["bssid"].lower(), pair["owe"]["bssid"].lower()}
    deadline = time.monotonic() + timeout
    up = False
    while not up and process.poll() is None and time.monotonic() < deadline:
        time.sleep(0.5)
        up = "AP-ENABLED" in log_path.read_text(errors="replace") and wanted <= beaconing()
    # Group keys are installed after the interfaces come up; give hostapd a moment to fail.
    time.sleep(1)
    if not up or process.poll() is not None or "FATAL_FAILURE" in log_path.read_text(errors="replace"):
        raise rig_error(f"OWE AP pair did not start on {interface}, see {log_path}")
    info = interface_info()
    (directory / "owe-ap.txt").write_text(info)
    return {"interface": interface, "channel": channel, "open": pair["open"], "owe": pair["owe"],
            "open_element": transition_element(pair["owe"]["bssid"], pair["owe"]["ssid"], 81, channel),
            "owe_element": transition_element(pair["open"]["bssid"], pair["open"]["ssid"])}


def main():
    """Bring the pair up by hand for a rig check, holding the same lock as a board run."""
    import importlib.util
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--interface", required=True)
    parser.add_argument("--channel", type=int, default=11)
    parser.add_argument("--pair", required=True, help='JSON {"open": {"ssid","bssid"}, "owe": {...}}')
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seconds", type=int, default=30)
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("capture", Path(__file__).with_name("capture-passive-pair.py"))
    capture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(capture)
    args.output.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        capture.lock(stack, f"c3-ap-{args.interface}.lock", 60)
        print(json.dumps(start(stack, args.interface, args.channel, json.loads(args.pair), args.output), indent=2))
        time.sleep(args.seconds)


if __name__ == "__main__":
    main()
