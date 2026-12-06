#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Receive-only promiscuous sniffer A/B: apps/promisc-count on two boards listening at once.

Both boards run Wi-Fi mode NULL with promiscuous receive and every filter on; neither ever
transmits. Each run flashes board A and board B with a pairing's images and records
--minutes of their 10 s windows. The next run swaps the images, so a board's antenna and
position cancel out of the image comparison: in a run the two images hear the same air.

    $RIG_PYTHON -B bench/app-ab/promisc_ab.py --port-a PORT_A --port-b PORT_B \\
        --retail OUT/retail/c3_diagnostic.bin --ours OUT/ours/c3_diagnostic.bin \\
        --rounds 3 --minutes 5 --output local/app-ab/runs/promisc1
    python3 -B bench/app-ab/promisc_ab.py --report local/app-ab/runs/promisc1

Only windows that end inside the span when both boards are counting are used, and rates are
per second of window time.
"""
import argparse
import collections
import contextlib
import gzip
import json
import math
import re
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from espnow_ab import Board, fields, flash, start_sniffer  # noqa: E402

TYPES = {0: "mgmt", 1: "ctrl", 2: "data"}
SUBTYPES = {
    0: ["assoc-req", "assoc-resp", "reassoc-req", "reassoc-resp", "probe-req", "probe-resp", "timing-adv", "m7",
        "beacon", "atim", "disassoc", "auth", "deauth", "action", "action-noack", "m15"],
    1: ["c0", "c1", "trigger", "tack", "beamform", "vht-ndp", "ctrl-ext", "wrapper", "block-ack-req", "block-ack",
        "ps-poll", "rts", "cts", "ack", "cf-end", "cf-end-ack"],
    2: ["data", "d1", "d2", "d3", "null", "d5", "d6", "d7", "qos-data", "qos-d9", "qos-d10", "qos-d11", "qos-null",
        "d13", "qos-cf-poll", "qos-cf-ack-poll"],
}


def parse(lines):
    """Windows keyed by number: host end time and the board's counts."""
    windows = {}
    for line in lines:
        stamp, _, text = line.partition(" ")
        parts = text.split(" ")
        if not parts or parts[0] not in ("WIN", "TS", "RH", "RATE", "NF", "BCN", "F") or len(parts) < 2:
            continue
        try:
            n = int(parts[1])
        except ValueError:
            continue
        w = windows.setdefault(n, {})
        if parts[0] == "WIN":
            f = fields(text)
            w.update(t=float(stamp), ms=int(f["ms"]), all=int(f["all"]), fail=int(f["fail"]), short=int(f["short"]),
                     cb=[int(x) for x in f["cb"].split(",")])
        elif parts[0] == "TS":
            w.setdefault("ts", {})[int(parts[2])] = [int(x) for x in parts[3].split(",")]
        elif parts[0] == "RH":
            w["rh"] = [int(x) for x in parts[2].split(",")]
        elif parts[0] == "RATE":
            w["rate"] = [int(x) for x in parts[2].split(",")]
            w["mcs"] = [int(x) for x in parts[4].split(",")]
            w.update({k.lower(): int(v) for k, v in re.findall(r"(HTX|HT40|AMPDU)=(\d+)", text)})
        elif parts[0] == "BCN":
            f = fields(text)
            w.setdefault("bcn", {})[parts[2]] = (int(f["n"]), int(f["rssi_sum"]))
        elif parts[0] == "F":
            w.setdefault("f", []).append(fields(text))
        elif parts[0] == "NF":
            f = fields(text)
            w["nf_sum"], w["nf_n"] = int(f["sum"]), int(f["n"])
    return {n: w for n, w in windows.items() if "t" in w and "nf_n" in w and n > 1}  # window 1 includes start-up


def total(windows):
    out = {"ms": 0, "all": 0, "fail": 0, "short": 0, "cb": [0] * 4, "ts": {t: [0] * 16 for t in TYPES},
           "rh": [0] * 40, "rate": [0] * 32, "mcs": [0] * 8, "htx": 0, "ht40": 0, "ampdu": 0, "nf_sum": 0, "nf_n": 0,
           "windows": len(windows), "bcn": {}, "f": []}
    for w in windows:
        for m, (n, rs) in w.get("bcn", {}).items():
            a = out["bcn"].setdefault(m, [0, 0])
            a[0] += n
            a[1] += rs
        out["f"] += w.get("f", [])
        for k in ("ms", "all", "fail", "short", "htx", "ht40", "ampdu", "nf_sum", "nf_n"):
            out[k] += w.get(k, 0)
        for k in ("cb", "rh", "rate", "mcs"):
            out[k] = [a + b for a, b in zip(out[k], w[k])]
        for t in TYPES:
            out["ts"][t] = [a + b for a, b in zip(out["ts"][t], w["ts"][t])]
    return out


def one_run(args, name, image_a, image_b, directory):
    directory.mkdir(parents=True, exist_ok=True)
    with contextlib.ExitStack() as stack:
        if args.sniffer:  # a third, independent receiver: the rig's monitor-mode card
            start_sniffer(stack, args.sniffer, args.channel, directory / "air.pcap")
        return _one_run(args, name, image_a, image_b, directory)


def _one_run(args, name, image_a, image_b, directory):
    threads = [threading.Thread(target=flash, args=(p, img, directory / f"flash-{tag}.log"))
               for tag, p, img in (("a", args.port_a, image_a), ("b", args.port_b, image_b))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    a, b = Board(args.port_a, directory / "serial-a.log"), Board(args.port_b, directory / "serial-b.log")
    a.start()
    b.start()
    record = {"pair": name, "image_a": str(image_a), "image_b": str(image_b), "minutes": args.minutes,
              "port_a": str(args.port_a), "port_b": str(args.port_b)}
    try:
        for board in (a, b):
            if not board.wait_for(r"^WIN ", 40, 0):
                raise RuntimeError(f"{board.port.name}: no WIN line")
        t0 = time.time()
        time.sleep(args.minutes * 60 + 1)
        t1 = time.time()
        record.update(t0=t0, t1=t1)
        record["ready"] = {tag: next((l for l in board.lines_since(0) if l.startswith("PROMISC ready")), None)
                           for tag, board in (("a", a), ("b", b))}
        record["panics"] = sum(1 for board in (a, b) for l in board.lines_since(0)
                               if re.search(r"Guru Meditation|abort\(\)|assert failed|Backtrace:", l))
        record["ok"] = True
    except Exception as exc:
        record["ok"], record["error"] = False, f"{type(exc).__name__}: {exc}"
    finally:
        a.stop.set()
        b.stop.set()
        a.join(3)
        b.join(3)
    (directory / "run.json").write_text(json.dumps(record, indent=1) + "\n")
    return record


def run_totals(directory, record):
    """Both boards' totals over windows that end within [t0 + 10, t1]."""
    out = {}
    for tag in ("a", "b"):
        log = directory / f"serial-{tag}.log"
        raw = log.read_bytes() if log.exists() else gzip.decompress(log.with_suffix(".log.gz").read_bytes())
        lines = raw.decode(errors="replace").splitlines()
        ws = [w for w in parse(lines).values() if record["t0"] + 10 <= w["t"] <= record["t1"]]
        out[tag] = total(ws)
    return out


def rate(t, value):
    return value * 1000 / t["ms"] if t["ms"] else float("nan")


def report(path):
    path = Path(path)
    runs = []
    for f in sorted([*path.glob("*/run.json"), *path.glob("*/run.json.gz")]):
        r = json.loads(gzip.decompress(f.read_bytes()) if f.suffix == ".gz" else f.read_text())
        if r.get("ok"):
            r["totals"] = run_totals(f.parent, r)
        runs.append(r)
    ok = [r for r in runs if r.get("ok")]
    out = [f"# Promiscuous sniffer A/B: {path}", ""]
    out.append(f"{len(ok)}/{len(runs)} runs ok; panics {sum(r.get('panics', 0) for r in ok)}. "
               "Rates are frames/s over the windows both boards counted. A/B = board A over board B.")
    out.append("")
    # Rows: totals, FCS-failed, per callback type, every type/subtype with traffic.
    rows = [("all", lambda t: t["all"]), ("fcs-failed", lambda t: t["fail"]), ("short", lambda t: t["short"])]
    rows += [(f"cb {n}", (lambda i: lambda t: t["cb"][i])(i)) for i, n in enumerate(["mgmt", "ctrl", "data", "misc"])]
    for ty, subs in SUBTYPES.items():
        for st, sname in enumerate(subs):
            if any(r["totals"][tag]["ts"][ty][st] for r in ok for tag in "ab"):
                rows.append((f"{TYPES[ty]}/{sname}", (lambda ty, st: lambda t: t["ts"][ty][st])(ty, st)))
    rows += [("HT (any MCS)", lambda t: sum(t["mcs"]) + t["htx"]), ("AMPDU", lambda t: t["ampdu"])]
    header = "| counter | " + " | ".join(f"{r['pair']} A | B | A/B" for r in ok) + " |"
    out += [header, "|---|" + "---|---|---|" * len(ok)]
    for label, get in rows:
        cells = []
        for r in ok:
            ta, tb = r["totals"]["a"], r["totals"]["b"]
            va, vb = rate(ta, get(ta)), rate(tb, get(tb))
            cells.append(f"{va:.2f} | {vb:.2f} | {va / vb:.3f}" if vb else f"{va:.2f} | {vb:.2f} | -")
        out.append(f"| {label} | " + " | ".join(cells) + " |")
    out.append("")
    # Image effect: with images swapped between runs, sqrt((A/B | A=ours) / (A/B | A=retail)) is ours/retail.
    out.append("## Image effect (ours / retail), board position cancelled")
    out.append("")
    out.append("For each counter: geometric mean of A/B over runs with A=ours, divided by the same with A=retail,"
               " square-rooted. 1.000 = no image effect.")
    out.append("")
    out.append("| counter | ours/retail | A/B when A=retail (per run) | A/B when A=ours (per run) |")
    out.append("|---|---|---|---|")
    for label, get in rows:
        ratios = {"RO": [], "OR": []}
        for r in ok:
            ta, tb = r["totals"]["a"], r["totals"]["b"]
            va, vb = rate(ta, get(ta)), rate(tb, get(tb))
            if va and vb:
                ratios[r["pair"]].append(va / vb)
        if ratios["RO"] and ratios["OR"]:
            g = lambda xs: math.exp(sum(map(math.log, xs)) / len(xs))  # noqa: E731
            effect = math.sqrt(g(ratios["OR"]) / g(ratios["RO"]))
            out.append(f"| {label} | {effect:.3f} | {' / '.join(f'{x:.3f}' for x in ratios['RO'])} | "
                       f"{' / '.join(f'{x:.3f}' for x in ratios['OR'])} |")
    out.append("")
    out.append("## RSSI histogram (intact frames, share of frames per 2 dB bin, summed over runs per image)")
    out.append("")
    hist = {"retail": [0] * 40, "ours": [0] * 40}
    for r in ok:
        image_a = "retail" if r["pair"] == "RO" else "ours"
        image_b = "ours" if image_a == "retail" else "retail"
        for tag, image in (("a", image_a), ("b", image_b)):
            hist[image] = [x + y for x, y in zip(hist[image], r["totals"][tag]["rh"])]
    sums = {k: sum(v) or 1 for k, v in hist.items()}
    out.append("| dBm | retail % | ours % |")
    out.append("|---|---|---|")
    for i in range(40):
        if hist["retail"][i] or hist["ours"][i]:
            out.append(f"| {-100 + 2 * i} | {100 * hist['retail'][i] / sums['retail']:.2f} | "
                       f"{100 * hist['ours'][i] / sums['ours']:.2f} |")
    out.append("")
    out.append("RSSI share by board and image (%, bins with at least 0.5% somewhere):")
    out.append("")
    cells = {}
    for r in ok:
        image_a = "retail" if r["pair"] == "RO" else "ours"
        for tag, image in (("a", image_a), ("b", "ours" if image_a == "retail" else "retail")):
            h = cells.setdefault((tag, image), [0] * 40)
            cells[(tag, image)] = [x + y for x, y in zip(h, r["totals"][tag]["rh"])]
    keys = [(t, i) for t in "ab" for i in ("retail", "ours") if (t, i) in cells]
    out.append("| dBm | " + " | ".join(f"{t.upper()} {i}" for t, i in keys) + " |")
    out.append("|---|" + "---|" * len(keys))
    for i in range(40):
        shares = [100 * cells[k][i] / (sum(cells[k]) or 1) for k in keys]
        if max(shares) >= 0.5:
            out.append(f"| {-100 + 2 * i} | " + " | ".join(f"{x:.2f}" for x in shares) + " |")
    out.append("")
    if any(r["totals"][t]["bcn"] for r in ok for t in "ab"):
        out.append("## Beacons per transmitter (detail variant; frames/s, mean RSSI)")
        out.append("")
        macs = collections.Counter()
        for r in ok:
            for t in "ab":
                for m, (n, _) in r["totals"][t]["bcn"].items():
                    macs[m] += n
        out.append("| transmitter | " + " | ".join(f"{r['pair']} A/B" for r in ok) + " | ours/retail |")
        out.append("|---|" + "---|" * (len(ok) + 1))
        for m, _ in macs.most_common(20):
            row, ratios = [], {"RO": [], "OR": []}
            for r in ok:
                ta, tb = r["totals"]["a"], r["totals"]["b"]
                na, ra = ta["bcn"].get(m, [0, 0])
                nb, rb = tb["bcn"].get(m, [0, 0])
                row.append(f"{rate(ta, na):.2f} ({ra / na if na else 0:.0f}) / {rate(tb, nb):.2f} ({rb / nb if nb else 0:.0f})")
                if na and nb:
                    ratios[r["pair"]].append(rate(ta, na) / rate(tb, nb))
            if ratios["RO"] and ratios["OR"]:
                g = lambda xs: math.exp(sum(map(math.log, xs)) / len(xs))  # noqa: E731
                eff = f"{math.sqrt(g(ratios['OR']) / g(ratios['RO'])):.3f}"
            else:
                eff = "-"
            out.append(f"| {m} | " + " | ".join(row) + f" | {eff} |")
        out.append("")
        out.append("## QoS-null and RTS frames per transmitter (detail variant; frames/s A / B per run)")
        out.append("")
        def kind_of(f):
            return "qos-null" if f["fc"][:2] == "c8" else "rts" if f["fc"][:2] == "b4" else f["fc"][:2]
        counts = {}
        for i, r in enumerate(ok):
            for t in "ab":
                for f in r["totals"][t]["f"]:
                    key = (kind_of(f), f["a2"])
                    counts.setdefault(key, collections.Counter())[(i, t)] += 1
        out.append("| kind | transmitter | " + " | ".join(r["pair"] for r in ok) + " | ours/retail |")
        out.append("|---|---|" + "---|" * (len(ok) + 1))
        for key, c in sorted(counts.items(), key=lambda kv: -sum(kv[1].values()))[:16]:
            row, ratios = [], {"RO": [], "OR": []}
            for i, r in enumerate(ok):
                va, vb = rate(r["totals"]["a"], c[(i, "a")]), rate(r["totals"]["b"], c[(i, "b")])
                row.append(f"{va:.2f} / {vb:.2f}")
                if va and vb:
                    ratios[r["pair"]].append(va / vb)
            if ratios["RO"] and ratios["OR"]:
                g = lambda xs: math.exp(sum(map(math.log, xs)) / len(xs))  # noqa: E731
                eff = f"{math.sqrt(g(ratios['OR']) / g(ratios['RO'])):.3f}"
            else:
                eff = "-"
            out.append(f"| {key[0]} | {key[1]} | " + " | ".join(row) + f" | {eff} |")
        out.append("")
    nf = {image: [] for image in ("retail", "ours")}
    for r in ok:
        image_a = "retail" if r["pair"] == "RO" else "ours"
        for tag, image in (("a", image_a), ("b", "ours" if image_a == "retail" else "retail")):
            t = r["totals"][tag]
            if t["nf_n"]:
                nf[image].append(t["nf_sum"] / t["nf_n"])
    out.append(f"Mean noise floor per board-run: retail {' / '.join(f'{x:.1f}' for x in nf['retail'])}; "
               f"ours {' / '.join(f'{x:.1f}' for x in nf['ours'])}")
    out.append("")
    rate_rows = []
    for code in range(32):
        if any(r["totals"][tag]["rate"][code] for r in ok for tag in "ab"):
            rate_rows.append(code)
    out.append("## Non-HT rate code (intact frames, frames/s; A / B per run)")
    out.append("")
    out.append("| rate code | " + " | ".join(r["pair"] for r in ok) + " |")
    out.append("|---|" + "---|" * len(ok))
    for code in rate_rows:
        out.append(f"| {code} | " + " | ".join(
            f"{rate(r['totals']['a'], r['totals']['a']['rate'][code]):.2f} / "
            f"{rate(r['totals']['b'], r['totals']['b']['rate'][code]):.2f}" for r in ok) + " |")
    text = "\n".join(out) + "\n"
    (path / "report.md").write_text(text)
    print(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", metavar="DIR")
    parser.add_argument("--port-a")
    parser.add_argument("--port-b")
    parser.add_argument("--retail", type=Path)
    parser.add_argument("--ours", type=Path)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--minutes", type=float, default=5)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sniffer", help="monitor-capable interface: record each run into air.pcap")
    parser.add_argument("--channel", type=int, default=11, help="the images' channel (for --sniffer)")
    args = parser.parse_args()
    if args.report:
        report(args.report)
        return
    import run_ab
    with contextlib.ExitStack() as stack:
        run_ab.lock(stack, f"c3-{Path(args.port_a).name}.lock")
        run_ab.lock(stack, f"c3-{Path(args.port_b).name}.lock")
        for round_index in range(args.rounds):
            for name, image_a, image_b in (("RO", args.retail, args.ours), ("OR", args.ours, args.retail)):
                directory = args.output / f"r{round_index + 1}-{name}"
                record = one_run(args, name, image_a, image_b, directory)
                print(f"{directory.name}: ok={record['ok']} {record.get('error', '')}", flush=True)
    report(args.output)


if __name__ == "__main__":
    main()
