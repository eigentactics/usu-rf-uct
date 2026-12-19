# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Compare the retail and removed SCANPROF scan profiles of one paired board round.

Retail is the reference: only BSSIDs the rig controls are compared (the firmware prints other BSSes
without identity, as "other" records with their index, channel and RSSI) (the primary AP and,
when the round ran it, the OWE-transition pair), because the real RF environment adds
and drops other APs between scans. Per profile and controlled BSSID both images must
agree on presence, SSID bytes, channel, authmode and ciphers. The eviction profile
(max_scan_ap_num) must stay within its cap in both images, and must keep the same
controlled BSSes when the RSSI ranking that decides eviction is unambiguous in both
images; when RSSI ties or near-ties make it ambiguous the round is "noisy", not failed.

Exit 0 for pass or noisy (printed), 1 for a retail/removed difference or a broken trace.
"""

import argparse
import json
from pathlib import Path
import re
import sys

BEGIN = re.compile(r"SCANPROF begin profile=(\w+) type=(\w+) show_hidden=(\d) cap=(\d+) ssid_hex=([0-9a-f]*)")
AP = re.compile(r"SCANPROF ap profile=(\w+) index=(\d+) bssid=([0-9a-f]{12}) ssid_hex=([0-9a-f]*) channel=(\d+) "
                r"rssi=(-?\d+) authmode=(\d+) pairwise=(\d+) group=(\d+)")
# A BSS that is not the rig's own: the firmware prints no identity, only its place, channel and RSSI.
OTHER = re.compile(r"SCANPROF ap profile=(\w+) index=(\d+) other channel=(\d+) rssi=(-?\d+)")
END = re.compile(r"SCANPROF end profile=(\w+) count=(\d+) records=(\d+) status=(\w+)")
STATION = re.compile(r"SCANPROF station owe_enabled=(\d)(?: ssid_hex=([0-9a-f]*) status=(\w+))?")
RETRY = re.compile(r"SCANPROF retry profile=(\w+) attempt=(\d+) previous_count=0")
DONE = re.compile(r"SCANPROF done status=(\w+) restore=(\w+)")
FIELDS = ("ssid_hex", "channel", "authmode", "pairwise", "group")
# RSSI differences below this between the last survivor and the first evicted BSS make the
# eviction outcome depend on per-beacon RSSI noise rather than on the implementation.
RANK_MARGIN_DB = 4
# Profiles whose scan must return the rig's hidden OWE BSS (show_hidden without a cap, or the directed
# scan for its SSID). When the round compares the OWE pair, such a profile without it in either image
# fails: a BSS neither image reports would otherwise compare nothing.
EXPECT_HIDDEN = ("passive_hidden_plain", "active_wildcard", "passive_hidden", "active_specific_owe")
REQUIRED = ("passive_hidden_plain", "active_wildcard", "active_specific_ap", "passive_visible",
            "passive_hidden", "eviction")


def mac(text):
    return ":".join(text[i:i + 2] for i in range(0, 12, 2))


def parse(path):
    profiles, station, done, current = {}, None, None, None
    for line in Path(path).read_text(errors="replace").splitlines():
        if match := BEGIN.fullmatch(line):
            current = profiles.setdefault(match[1], {"type": match[2], "show_hidden": int(match[3]),
                                                     "cap": int(match[4]), "ssid_hex": match[5], "aps": []})
            if current.get("end"):
                raise ValueError(f"{path}: profile {match[1]} printed twice")
        elif match := AP.fullmatch(line):
            if current is None or match[1] not in profiles or profiles[match[1]] is not current:
                raise ValueError(f"{path}: record outside its profile: {line}")
            current["aps"].append(dict(index=int(match[2]), bssid=mac(match[3]), ssid_hex=match[4],
                                       channel=int(match[5]), rssi=int(match[6]), authmode=int(match[7]),
                                       pairwise=int(match[8]), group=int(match[9])))
        elif match := OTHER.fullmatch(line):
            if current is None or match[1] not in profiles or profiles[match[1]] is not current:
                raise ValueError(f"{path}: record outside its profile: {line}")
            current["aps"].append(dict(index=int(match[2]), bssid=None, channel=int(match[3]), rssi=int(match[4])))
        elif match := END.fullmatch(line):
            if current is None or profiles.get(match[1]) is not current:
                raise ValueError(f"{path}: unmatched end: {line}")
            current["end"] = dict(count=int(match[2]), records=int(match[3]), status=match[4])
            current = None
        elif match := RETRY.fullmatch(line):
            if current is None or profiles.get(match[1]) is not current:
                raise ValueError(f"{path}: retry outside its profile: {line}")
            current["attempts"] = int(match[2])
        elif match := STATION.fullmatch(line):
            station = dict(owe_enabled=int(match[1]), ssid_hex=match[2], status=match[3])
        elif match := DONE.fullmatch(line):
            done = dict(status=match[1], restore=match[2])
    return profiles, station, done


def check(retail_log, source_log, run):
    result = {"verdict": "pass", "differences": [], "noise": [], "profiles": {}}
    images = {"retail": parse(retail_log), "removed": parse(source_log)}
    for image, (profiles, station, done) in images.items():
        if done is None or done != {"status": "ESP_OK", "restore": "ESP_OK"}:
            result["differences"].append(f"{image}: SCANPROF did not finish cleanly ({done})")
        for name, profile in profiles.items():
            end = profile.get("end")
            if (not end or end["status"] != "ESP_OK" or end["count"] != end["records"]
                    or end["records"] != len(profile["aps"])):
                result["differences"].append(f"{image}: profile {name} incomplete ({end})")
        missing = set(REQUIRED) - set(profiles)
        if missing:
            result["differences"].append(f"{image}: missing profiles {sorted(missing)}")
    if set(images["retail"][0]) != set(images["removed"][0]):
        result["differences"].append(f"profile sets differ: {sorted(images['retail'][0])} vs "
                                     f"{sorted(images['removed'][0])}")
    if images["retail"][1] != images["removed"][1]:
        result["differences"].append(f"station setup differs: {images['retail'][1]} vs {images['removed'][1]}")

    controlled = {run["bssid"].lower(): "primary"}
    owe = run.get("owe_pair")
    station = images["retail"][1] or {}
    if owe and station.get("owe_enabled"):
        controlled[owe["open"]["bssid"].lower()] = "owe_open"
        controlled[owe["owe"]["bssid"].lower()] = "owe_hidden"
        result["owe"] = {"status": "compared", "open": owe["open"], "owe": owe["owe"]}
    else:
        reason = "rig ran no OWE-transition pair" if not owe else "firmware built without the OWE pair"
        result["owe"] = {"status": "skipped", "reason": reason}
    result["controlled"] = controlled

    for name in sorted(set(images["retail"][0]) & set(images["removed"][0])):
        rows = {}
        for role, label in controlled.items():
            seen = {}
            for image in images:
                record = next((ap for ap in images[image][0][name]["aps"] if ap["bssid"] == role), None)
                seen[image] = record and {key: record[key] for key in FIELDS + ("rssi", "index")}
            rows[label] = seen
            if label == "owe_hidden" and name in EXPECT_HIDDEN and seen["retail"] is None and seen["removed"] is None:
                result["differences"].append(f"{name}: owe_hidden {role} reported by neither image")
            if (seen["retail"] is None) != (seen["removed"] is None):
                result["differences"].append(
                    f"{name}: {label} {role} present only in {'retail' if seen['retail'] else 'removed'} "
                    f"({seen['retail'] or seen['removed']})")
            elif seen["retail"]:
                for key in FIELDS:
                    if seen["retail"][key] != seen["removed"][key]:
                        result["differences"].append(
                            f"{name}: {label} {key} retail={seen['retail'][key]} removed={seen['removed'][key]}")
        result["profiles"][name] = {
            "counts": {image: len(images[image][0][name]["aps"]) for image in images},
            "attempts": {image: images[image][0][name].get("attempts", 1) for image in images},
            "controlled": rows,
        }

    if "eviction" in result["profiles"] and "passive_visible" in result["profiles"]:
        eviction = {"cap": images["retail"][0]["eviction"]["cap"]}
        cap = eviction["cap"]
        unambiguous, survivors, strongest = {}, {}, {}
        for image in images:
            kept = images[image][0]["eviction"]["aps"]
            if cap == 0 or len(kept) > cap:
                result["differences"].append(f"eviction: {image} kept {len(kept)} records with cap {cap}")
            survivors[image] = sorted(controlled[ap["bssid"]] for ap in kept if ap["bssid"] in controlled)
            # The same scan type without a cap, run just before, is the reference visibility.
            ordered = sorted(images[image][0]["passive_visible"]["aps"], key=lambda ap: -ap["rssi"])
            gap = (ordered[cap - 1]["rssi"] - ordered[cap]["rssi"]) if len(ordered) > cap else None
            unambiguous[image] = gap is None or gap >= RANK_MARGIN_DB
            strongest[image] = sorted(controlled[ap["bssid"]] for ap in ordered[:cap] if ap["bssid"] in controlled)
            eviction[image] = {"kept": len(kept), "visible_uncapped": len(ordered), "rank_gap_db": gap,
                               "controlled_survivors": survivors[image],
                               "controlled_strongest_uncapped": strongest[image]}
        if len(images["retail"][0]["passive_visible"]["aps"]) <= cap:
            result["noise"].append("eviction: no more BSSes than the cap were visible, so nothing was evicted")
        if survivors["retail"] != survivors["removed"]:
            if all(unambiguous.values()) and strongest["retail"] == strongest["removed"]:
                result["differences"].append(f"eviction: controlled survivors differ with an unambiguous ranking: "
                                             f"retail={survivors['retail']} removed={survivors['removed']}")
            else:
                result["noise"].append(f"eviction: controlled survivors differ, RSSI ranking ambiguous: "
                                       f"retail={survivors['retail']} removed={survivors['removed']}")
        eviction["unambiguous"] = unambiguous
        result["eviction"] = eviction
        # The controlled comparison above covers the eviction rows; RSSI-driven presence is noise there.
        evicted_presence = [d for d in result["differences"] if d.startswith("eviction: ") and " present only in " in d]
        if evicted_presence and not (all(unambiguous.values()) and strongest["retail"] == strongest["removed"]):
            for difference in evicted_presence:
                result["differences"].remove(difference)
                result["noise"].append(difference + " (ambiguous ranking)")
    if result["differences"]:
        result["verdict"] = "fail"
    elif result["noise"]:
        result["verdict"] = "noisy"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("retail", type=Path, help="retail-serial.log")
    parser.add_argument("source", type=Path, help="source-serial.log (removed image)")
    parser.add_argument("--run", type=Path, help="run.json of the round (default: beside the logs)")
    parser.add_argument("--json", type=Path, help="also write the result here")
    args = parser.parse_args()
    run = json.loads((args.run or args.source.parent / "run.json").read_text())
    try:
        result = check(args.retail, args.source, run)
    except ValueError as exc:
        result = {"verdict": "fail", "differences": [str(exc)]}
    text = json.dumps(result, indent=2)
    if args.json:
        args.json.write_text(text + "\n")
    print(text)
    print(f"SCANPROF comparison: {result['verdict']}"
          + "".join(f"\n  difference: {d}" for d in result["differences"])
          + "".join(f"\n  noise: {n}" for n in result.get("noise", [])), file=sys.stderr)
    return 1 if result["verdict"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
