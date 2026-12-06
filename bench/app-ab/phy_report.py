#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Summarize run_ab.py PHY A/B output (--phy-* phases), per setup and image, as markdown (+ --json).

    phy_report.py [--label NAME=DIR ...] DIR [DIR ...] [--json OUT.json]

Each DIR is a run_ab.py --output directory (summary.json + one directory per run). The label of a
DIR is its --label, else its parent directory's name (e.g. the rig). For every image it reports the
median and the range over runs of each run's own value:
  load      blob KiB/s (median of the run), hello p50, board RSSI of the AP, AP-side signal of the board
  txpower   per step: read-back, AP-side signal (median of the step's samples), KiB/s
  channels  per channel: AP up -> board connected / IP / reachable (s), KiB/s, both RSSI views
  boots     per calibration mode: esp_wifi_start duration (PHY enable + calibration), connected and IP
            on the board's clock, host reset -> IP line; and the stored calibration blobs (cal-K.bin):
            per image, how many bytes vary across its full-calibration boots, and how many bytes of each
            image's blobs fall outside retail's per-byte envelope (min..max over retail's boots).
            Timing-sensitive readings (TIMING_BYTES: the RC-calibration code and its derived filter codes,
            and the TX-cap code; evidence/cal-anomaly) are compared with a +-TIMING_ALLOWANCE LSB allowance
            and reported in their own columns; a reading further out than the allowance still counts as a
            behaviour difference. The checksum bytes 752-755 count only when the stored checksum is wrong
            (they follow from every other byte). The timing bytes' retail envelope also takes the full-cal
            blobs of other retail sessions on the same board (--timing-retail LABEL=DIR); the sessions that
            formed it are printed.
"""
import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path


# S3 esp_phy_calibration_data_t: blob byte N = phy_param byte N-12 (phy_rfcal_data_sub).  These bytes are hardware
# readings whose value at the fixed read time depends on code layout (instruction-fetch timing): see
# targets/esp32s3/phy_ab/evidence/cal-anomaly/README.md.  The allowance is deliberately one LSB.
TIMING_BYTES = {202: "TX-cap code (phy_param 190, ram_set_txcap_reg)", 370: "RC-cal dout (phy_param 0x166, rc_cal)",
                **{i: f"RC-cal derived filter code (phy_param {i - 12:#x}, rc_cal)" for i in range(371, 379)}}
TIMING_ALLOWANCE = 1
CHECKSUM = range(752, 756)          # ~(sum of the 188 little-endian words of bytes 0..751), phy_rfcal_data_check


def checksum_ok(blob):
    if len(blob) < 756:
        return True
    total = sum(int.from_bytes(blob[i:i + 4], "little") for i in range(0, 752, 4)) & 0xFFFFFFFF
    return (~total & 0xFFFFFFFF) == int.from_bytes(blob[752:756], "little")


def envelope_of(blobs):
    return [(min(b[i] for b in blobs), max(b[i] for b in blobs)) for i in range(len(blobs[0]))]


def merge_timing(envelope, extra):
    """`envelope` with the timing bytes' ranges widened to `extra` blobs (other retail sessions of the same board)."""
    if not extra:
        return envelope
    out = list(envelope)
    for i in TIMING_BYTES:
        if i < len(out):
            out[i] = (min([out[i][0]] + [b[i] for b in extra]), max([out[i][1]] + [b[i] for b in extra]))
    return out


def classify_blob(blob, envelope):
    """(behaviour bytes outside the envelope, timing bytes outside it but within the allowance, timing bytes beyond
    the allowance).  Timing bytes beyond the allowance are included in the behaviour count."""
    behaviour, within, beyond = 0, [], []
    valid = checksum_ok(blob)
    for i, (lo, hi) in enumerate(envelope):
        if lo <= blob[i] <= hi:
            continue
        if i in CHECKSUM and valid:
            continue
        if i in TIMING_BYTES:
            if lo - TIMING_ALLOWANCE <= blob[i] <= hi + TIMING_ALLOWANCE:
                within.append(i)
                continue
            beyond.append(i)
        behaviour += 1
    return behaviour, within, beyond


def calibration_fields(blobs, envelope):
    rows = [classify_blob(b, envelope) for b in blobs]
    fields = {"bytes_outside_retail_envelope": med_range([r[0] for r in rows]),
              "timing_bytes_within_allowance": med_range([len(r[1]) for r in rows]),
              "timing_bytes_beyond_allowance": med_range([len(r[2]) for r in rows])}
    seen = sorted({i for r in rows for i in r[1] + r[2]})
    if seen:
        fields["timing_detail"] = {str(i): {"what": TIMING_BYTES[i], "retail": list(envelope[i]),
                                            "image": [min(b[i] for b in blobs), max(b[i] for b in blobs)],
                                            "beyond_allowance": any(i in r[2] for r in rows)} for i in seen}
    fields["checksum_invalid"] = sum(not checksum_ok(b) for b in blobs)
    return fields


def med_range(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {"n": len(values), "median": round(statistics.median(values), 2), "min": min(values), "max": max(values)}


def fmt(cell):
    if not cell:
        return "-"
    if cell["n"] == 1 or cell["min"] == cell["max"]:
        return f"{cell['median']:g} (n={cell['n']})"
    return f"{cell['median']:g} ({cell['min']:g}..{cell['max']:g}, n={cell['n']})"


def num(text):
    try:
        return float(str(text).split()[0])
    except (ValueError, IndexError):
        return None


def load_runs(directory):
    runs = []
    for path in sorted(Path(directory).glob("*/run.json")):
        record = json.loads(path.read_text())
        record["_dir"] = path.parent
        runs.append(record)
    return runs


def full_cal_blobs(records):
    """The stored blobs of the full-calibration boots of run records (cal-K.bin)."""
    blobs = []
    for record in records:
        for boot in record.get("phy", {}).get("boots", {}).get("boots", []):
            path = record["_dir"] / f"cal-{boot['boot']}.bin"
            if boot["cal_requested"] == "full" and path.is_file():
                blobs.append(path.read_bytes())
    return blobs


def session_name(directory):
    path = Path(directory).resolve()
    return f"{path.parent.name}/{path.name}"


def collect(groups, timing_retail=None):
    """groups: {label: [run records]} -> nested summary.  timing_retail: {label: [(session, [blobs])]}, other retail
    sessions of the same board whose full-cal blobs join the timing bytes' envelope."""
    timing_retail = timing_retail or {}
    out = {}
    for label, runs in groups.items():
        images = defaultdict(list)
        for record in runs:
            images[record.get("image")].append(record)
        setup = out[label] = {}
        retail_env = None
        blobs_by_image = {}
        for image, records in images.items():
            entry = setup[image] = {"runs": len(records), "outcomes": sorted({r.get("outcome") for r in records})}
            loads = [r["load"] for r in records if r.get("load")]
            entry["load"] = {
                "blob_kib_s": med_range([l["blob"]["throughput_kib_s"]["median"] for l in loads if l["blob"]["ok"]]),
                "hello_p50_ms": med_range([l["hello"]["latency"].get("p50_ms") for l in loads if l["hello"]["ok"]]),
                "board_rssi": med_range([num(r.get("final_status", {}).get("rssi")) for r in records]),
                "ap_signal": med_range([num(r.get("station_after", {}).get("signal")) for r in records]),
            }
            phys = [r["phy"] for r in records if r.get("phy")]
            steps = defaultdict(list)
            for phy in phys:
                for step in phy.get("txpower", {}).get("steps", []):
                    steps[step["dbm"]].append(step)
            entry["txpower"] = {str(dbm): {
                "readback_dbm": sorted({s["readback_qdbm"] / 4 for s in items if s["readback_qdbm"] is not None}),
                "ap_signal": med_range([s["ap_signal"].get("signal", {}).get("median") for s in items]),
                "ap_signal_avg": med_range([s["ap_signal"].get("signal_avg", {}).get("median") for s in items]),
                "board_rssi": med_range([s["board_rssi"] for s in items]),
                "blob_kib_s": med_range([s["blob_kib_s_median"] for s in items]),
                "failures": sum(s["failures"] for s in items)} for dbm, items in sorted(steps.items())}
            chans = defaultdict(list)
            for phy in phys:
                for step in phy.get("channels", {}).get("steps", []):
                    chans[step["channel"]].append(step)
            entry["channels"] = {str(ch): {
                "board_connected_s": med_range([s.get("board_connected_s") for s in items]),
                "board_ip_s": med_range([s.get("board_ip_s") for s in items]),
                "reachable_s": med_range([s.get("reachable_s") for s in items]),
                "blob_kib_s": med_range([s.get("blob_kib_s_median") for s in items]),
                "ap_signal": med_range([s.get("ap_signal", {}).get("signal", {}).get("median") for s in items]),
                "board_rssi": med_range([s.get("board_rssi") for s in items]),
                "not_reached": sum(s.get("reachable_s") is None for s in items)} for ch, items in sorted(chans.items())}
            boots = defaultdict(list)
            blobs = []
            for record in records:
                for boot in record.get("phy", {}).get("boots", {}).get("boots", []):
                    boots[boot["cal_requested"]].append(boot)
                    path = record["_dir"] / f"cal-{boot['boot']}.bin"
                    if boot["cal_requested"] == "full" and path.is_file():
                        blobs.append(path.read_bytes())
            entry["boots"] = {}
            for mode, items in sorted(boots.items()):
                board = [b.get("board") or {} for b in items]
                entry["boots"][mode] = {
                    "n": len(items), "errors": sum("error" in b for b in items),
                    "wifi_start_ms": med_range([d["wifi_start_us"] / 1000 for d in board if "wifi_start_us" in d]),
                    "t_connected_ms": med_range([d.get("t_connected_ms") for d in board if d.get("t_connected_ms", -1) >= 0]),
                    "t_ip_ms": med_range([d.get("t_ip_ms") for d in board if d.get("t_ip_ms", -1) >= 0]),
                    "host_reset_to_ip_s": med_range([b.get("host_reset_to_ip_s") for b in items]),
                    "reset_reasons": sorted({d.get("reset_reason") for d in board if d}),
                    "extra_resets": sum(b.get("rom_banners_seen", 1) > 1 for b in items),
                    "cal_modes_seen": sorted({d.get("cal_mode") for d in board if d}),
                }
            blobs = [b for b in blobs if len(b) == len(blobs[0])] if blobs else []
            blobs_by_image[image] = blobs
            if blobs:
                varying = sum(len({b[i] for b in blobs}) > 1 for i in range(len(blobs[0])))
                entry["calibration"] = {"full_boots": len(blobs), "distinct_blobs": len(set(blobs)),
                                        "bytes": len(blobs[0]), "bytes_varying_across_boots": varying}
            if image == "retail" and blobs:
                retail_env = envelope_of(blobs)
        retail_blobs = blobs_by_image.get("retail") or []
        extra = [b for _, items in timing_retail.get(label, []) for b in items if retail_blobs and len(b) == len(retail_blobs[0])]
        if retail_blobs:
            sessions = sorted({session_name(r["_dir"].parent) for r in images.get("retail", [])})
            setup["retail"]["calibration"]["timing_envelope_sessions"] = (
                [dict(session=", ".join(sessions), full_boots=len(retail_blobs))]
                + [dict(session=name, full_boots=len(items)) for name, items in timing_retail.get(label, [])])
            retail_env = merge_timing(retail_env, extra)
        if len(retail_blobs) >= 3:
            # The yardstick: each retail blob against the envelope of the other retail blobs.
            loo = []
            for j, blob in enumerate(retail_blobs):
                rest = retail_blobs[:j] + retail_blobs[j + 1:]
                loo.append(classify_blob(blob, merge_timing(envelope_of(rest), extra)))
            setup["retail"]["calibration"].update({
                "bytes_outside_retail_envelope": med_range([r[0] for r in loo]) | {"leave_one_out": True},
                "timing_bytes_within_allowance": med_range([len(r[1]) for r in loo]) | {"leave_one_out": True},
                "timing_bytes_beyond_allowance": med_range([len(r[2]) for r in loo]) | {"leave_one_out": True},
                "checksum_invalid": sum(not checksum_ok(b) for b in retail_blobs)})
        if retail_env:
            for image, blobs in blobs_by_image.items():
                if blobs and image != "retail" and len(blobs[0]) == len(retail_env):
                    setup[image].setdefault("calibration", {}).update(calibration_fields(blobs, retail_env))
    return out


def run_metrics(record):
    """One value per metric for a run (the run's own median where a phase has several samples)."""
    m = {}
    load = record.get("load")
    if load:
        if load["blob"]["ok"]:
            m["load blob KiB/s"] = load["blob"]["throughput_kib_s"]["median"]
        m["load hello p50 ms"] = load["hello"]["latency"].get("p50_ms")
        m["load echo p50 ms"] = load["echo"]["latency"].get("p50_ms")
    m["board RSSI (status)"] = num(record.get("final_status", {}).get("rssi"))
    m["AP signal after load"] = num(record.get("station_after", {}).get("signal"))
    phy = record.get("phy") or {}
    for step in phy.get("txpower", {}).get("steps", []):
        m[f"txpower {step['dbm']} AP signal"] = step["ap_signal"].get("signal", {}).get("median")
        m[f"txpower {step['dbm']} read-back dBm"] = step["readback_qdbm"] / 4 if step["readback_qdbm"] is not None else None
        m[f"txpower {step['dbm']} KiB/s"] = step["blob_kib_s_median"]
    for step in phy.get("channels", {}).get("steps", []):
        m[f"channel {step['channel']} connected s"] = step.get("board_connected_s")
        m[f"channel {step['channel']} reachable s"] = step.get("reachable_s")
        m[f"channel {step['channel']} KiB/s"] = step.get("blob_kib_s_median")
    boots = phy.get("boots", {}).get("boots", [])
    for mode in ("full", "partial"):
        board = [b.get("board") or {} for b in boots if b["cal_requested"] == mode]
        starts = [d["wifi_start_us"] / 1000 for d in board if "wifi_start_us" in d]
        conns = [d["t_connected_ms"] for d in board if d.get("t_connected_ms", -1) >= 0]
        if starts:
            m[f"boot {mode} esp_wifi_start ms"] = statistics.median(starts)
        if conns:
            m[f"boot {mode} connected ms"] = statistics.median(conns)
    return {k: v for k, v in m.items() if v is not None}


def serial_anomalies(record):
    path = record["_dir"] / "serial.log"
    text = path.read_text(errors="replace") if path.is_file() else ""
    lines = text.splitlines()
    boots = len(record.get("phy", {}).get("boots", {}).get("boots", []))
    resets = sum(l.startswith("ESP-ROM:") for l in lines)
    errors = [l for l in lines if l.startswith("E (")]
    return {"panics": sum(("Guru Meditation" in l or "abort()" in l or "assert" in l.lower() or "Backtrace" in l)
                          for l in lines),
            "unexpected_resets": max(0, resets - 1 - boots), "error_lines": len(errors),
            "boots_unreachable": sum(b.get("reachable_after_ip_s") is None or "error" in b
                                     for b in record.get("phy", {}).get("boots", {}).get("boots", [])),
            "phy_errors": record.get("phy", {}).get("errors", 0),
            "failed_runs": record.get("outcome") != "passed",
            "error_samples": sorted({l.split(")", 1)[-1].strip()[:100] for l in errors})[:5]}


def compare(base_runs, runs):
    """Per metric: baseline range, this image's runs, and the verdict."""
    base, mine = defaultdict(list), defaultdict(list)
    for r in base_runs:
        for k, v in run_metrics(r).items():
            base[k].append(v)
    for r in runs:
        for k, v in run_metrics(r).items():
            mine[k].append(v)
    out = {}
    for k in mine:
        if not base.get(k):
            continue
        lo, hi = min(base[k]), max(base[k])
        if "signal" in k or "RSSI" in k:
            lo, hi = lo - 1, hi + 1        # whole-dB readings: one step of quantization is not a difference
        above = sum(v > hi for v in mine[k])
        below = sum(v < lo for v in mine[k])
        n = len(mine[k])
        if above == n or below == n:
            verdict = "differs"
        elif max(above, below) > n / 2:
            verdict = "borderline"
        else:
            verdict = "within"
        out[k] = {"baseline": [lo, hi], "baseline_median": statistics.median(base[k]), "values": mine[k],
                  "median": statistics.median(mine[k]), "above": above, "below": below, "verdict": verdict}
    return out


def verdicts(groups, pairs):
    out = {}
    for label, runs in groups.items():
        by = defaultdict(list)
        for r in runs:
            by[r.get("image")].append(r)
        section = out[label] = {"serial": {}, "comparisons": {}}
        for image, records in by.items():
            agg = defaultdict(int)
            samples = set()
            for r in records:
                a = serial_anomalies(r)
                for key in ("panics", "unexpected_resets", "error_lines", "boots_unreachable", "phy_errors",
                            "failed_runs"):
                    agg[key] += a[key]
                samples |= set(a["error_samples"])
            section["serial"][image] = dict(agg) | {"error_samples": sorted(samples)[:6]}
        for base, other in pairs:
            if base in by and other in by and base != other:
                section["comparisons"][f"{other} vs {base}"] = compare(by[base], by[other])
    return out


def verdict_markdown(result):
    lines = []
    for label, section in result.items():
        lines.append(f"## {label}: verdicts\n")
        lines += ["| image | failed runs | PHY-phase errors | boots unreachable after IP | panics/asserts | "
                  "unexpected resets | E lines | samples |", "|---|---|---|---|---|---|---|---|"]
        for image, a in section["serial"].items():
            lines.append(f"| {image} | {a['failed_runs']} | {a['phy_errors']} | {a['boots_unreachable']} | "
                         f"{a['panics']} | {a['unexpected_resets']} | {a['error_lines']} | "
                         f"{'; '.join(a['error_samples']) or '-'} |")
        for name, metrics in section["comparisons"].items():
            lines += ["", f"**{name}** (differs = every run outside the baseline's run-to-run range, same side; RSSI/signal ranges widened by 1 dB)", "",
                      "| metric | baseline median (range) | this median | runs above / below | verdict |",
                      "|---|---|---|---|---|"]
            for k, c in metrics.items():
                mark = f"**{c['verdict']}**" if c["verdict"] != "within" else "within"
                lines.append(f"| {k} | {c['baseline_median']:g} ({c['baseline'][0]:g}..{c['baseline'][1]:g}) | "
                             f"{c['median']:g} | {c['above']} / {c['below']} of {len(c['values'])} | {mark} |")
        lines.append("")
    return "\n".join(lines)


def markdown(summary):
    lines = []
    for label, setup in summary.items():
        lines.append(f"## {label}\n")
        lines.append("| image | runs | outcomes | blob KiB/s | hello p50 ms | board RSSI | AP signal |")
        lines.append("|---|---|---|---|---|---|---|")
        for image, e in setup.items():
            l = e["load"]
            lines.append(f"| {image} | {e['runs']} | {','.join(map(str, e['outcomes']))} | {fmt(l['blob_kib_s'])} | "
                         f"{fmt(l['hello_p50_ms'])} | {fmt(l['board_rssi'])} | {fmt(l['ap_signal'])} |")
        if any(e["txpower"] for e in setup.values()):
            lines += ["", "TX power steps (AP-side signal of the board's frames, dBm):", "",
                      "| image | dBm | read-back | AP signal | AP signal avg | board RSSI | blob KiB/s | failures |",
                      "|---|---|---|---|---|---|---|---|"]
            for image, e in setup.items():
                for dbm, s in e["txpower"].items():
                    lines.append(f"| {image} | {dbm} | {s['readback_dbm']} | {fmt(s['ap_signal'])} | {fmt(s['ap_signal_avg'])} | "
                                 f"{fmt(s['board_rssi'])} | {fmt(s['blob_kib_s'])} | {s['failures']} |")
        if any(e["channels"] for e in setup.values()):
            lines += ["", "Channel changes (seconds from the AP up on the new channel):", "",
                      "| image | ch | connected s | IP s | reachable s | blob KiB/s | AP signal | board RSSI | not reached |",
                      "|---|---|---|---|---|---|---|---|---|"]
            for image, e in setup.items():
                for ch, s in e["channels"].items():
                    lines.append(f"| {image} | {ch} | {fmt(s['board_connected_s'])} | {fmt(s['board_ip_s'])} | "
                                 f"{fmt(s['reachable_s'])} | {fmt(s['blob_kib_s'])} | {fmt(s['ap_signal'])} | "
                                 f"{fmt(s['board_rssi'])} | {s['not_reached']} |")
        if any(e["boots"] for e in setup.values()):
            lines += ["", "Boots (board clock from reset; esp_wifi_start = PHY enable + RF calibration):", "",
                      "| image | cal | boots | errors | esp_wifi_start ms | connected ms | IP ms | host reset->IP s | "
                      "reset reasons | extra resets |", "|---|---|---|---|---|---|---|---|---|---|"]
            for image, e in setup.items():
                for mode, s in e["boots"].items():
                    lines.append(f"| {image} | {mode} | {s['n']} | {s['errors']} | {fmt(s['wifi_start_ms'])} | "
                                 f"{fmt(s['t_connected_ms'])} | {fmt(s['t_ip_ms'])} | {fmt(s['host_reset_to_ip_s'])} | "
                                 f"{s['reset_reasons']} | {s['extra_resets']} |")
            cal = [(image, e["calibration"]) for image, e in setup.items() if e.get("calibration")]
            if cal:
                lines += ["", f"Calibration blobs against retail's per-byte envelope (retail: leave-one-out). Behaviour bytes exclude the "
                          f"timing-sensitive readings (bytes {', '.join(str(i) for i in sorted(TIMING_BYTES))}) while they stay within "
                          f"+-{TIMING_ALLOWANCE} LSB of the envelope, and the checksum (752-755) while it is valid; a timing byte further "
                          f"out counts as behaviour and in the last column (targets/esp32s3/phy_ab/evidence/cal-anomaly).", "",
                          "Timing bytes' retail envelope formed from: " + "; ".join(
                              f"{t['session']} ({t['full_boots']} full-cal boots)"
                              for t in (setup.get("retail", {}).get("calibration", {}).get("timing_envelope_sessions") or [])) + ".", "",
                          "| image | full-cal blobs | distinct | bytes varying across boots | behaviour bytes outside envelope | "
                          f"timing bytes within +-{TIMING_ALLOWANCE} | timing bytes beyond +-{TIMING_ALLOWANCE} | bad checksums |",
                          "|---|---|---|---|---|---|---|---|"]
                for image, c in cal:
                    lines.append(f"| {image} | {c.get('full_boots', '-')} | {c.get('distinct_blobs', '-')} | "
                                 f"{c.get('bytes_varying_across_boots', '-')} of {c.get('bytes', '-')} | "
                                 f"{fmt(c.get('bytes_outside_retail_envelope'))} | {fmt(c.get('timing_bytes_within_allowance'))} | "
                                 f"{fmt(c.get('timing_bytes_beyond_allowance'))} | {c.get('checksum_invalid', '-')} |")
                detail = [(image, i, d) for image, c in cal for i, d in (c.get("timing_detail") or {}).items()]
                if detail:
                    lines += ["", "| image | timing byte | reading | retail range | image range | beyond allowance |", "|---|---|---|---|---|---|"]
                    for image, i, d in detail:
                        lines.append(f"| {image} | {i} | {d['what']} | {d['retail'][0]}..{d['retail'][1]} | "
                                     f"{d['image'][0]}..{d['image'][1]} | {'YES' if d['beyond_allowance'] else 'no'} |")
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dirs", nargs="*", type=Path)
    parser.add_argument("--label", action="append", default=[], metavar="NAME=DIR")
    parser.add_argument("--json", type=Path)
    parser.add_argument("--timing-retail", action="append", default=[], metavar="LABEL=DIR",
                        help="another retail session (run_ab.py output) on LABEL's board: its full-cal blobs join the "
                             "timing bytes' retail envelope (only those bytes)")
    parser.add_argument("--baseline", default="retail", help="image the others are judged against")
    parser.add_argument("--pair", action="append", default=[], metavar="BASE:OTHER",
                        help="also judge OTHER against BASE's range (e.g. ours_phy:ours_full)")
    args = parser.parse_args()
    groups = defaultdict(list)
    for item in args.label:
        name, _, path = item.partition("=")
        groups[name] += load_runs(path)
    for path in args.dirs:
        groups[path.resolve().parent.name + "/" + path.name] += load_runs(path)
    timing_retail = defaultdict(list)
    for item in args.timing_retail:
        name, _, path = item.partition("=")
        if name not in groups:
            parser.error(f"--timing-retail {name}: no such label")
        runs = [r for r in load_runs(path) if r.get("image") == "retail"]
        timing_retail[name].append((session_name(path), full_cal_blobs(runs)))
    summary = collect(groups, timing_retail)
    images = sorted({r.get("image") for runs in groups.values() for r in runs} - {args.baseline, None})
    pairs = [(args.baseline, image) for image in images] + [tuple(p.split(":", 1)) for p in args.pair]
    judged = verdicts(groups, pairs)
    print(markdown(summary))
    print(verdict_markdown(judged))
    if args.json:
        args.json.write_text(json.dumps({"summary": summary, "verdicts": judged}, indent=1) + "\n")


if __name__ == "__main__":
    main()
