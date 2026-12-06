#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Score a run's modeled energy for the power fanout, gated by hard constraints.

    python3 -B bench/power-trace/score.py CANDIDATE [--baseline BASELINE] [--model MODEL.json]
        [--image NAME] [--json OUT]

CANDIDATE and BASELINE are run directories:
- run_ab.py output (summary.json plus <security>-r<n>-<image>/ with run.json and serial.log);
- a mesh run (one log per node: *root*.log and *child*.log, host-timestamped or not);
- or a fixture log with `# <image>` sections of PWR lines (power-trace-01/02 style).
--image picks one image when the directory holds several.

**Energy.** model.py's coefficients applied to each PWR window. The first window (boot,
association, calibration) is dropped. Reported as J per hour over all windows, and separately
over idle windows (< 20 TX attempts) and busy ones. For a mesh run, energy is per node and the
total. Compare runs with the same workload: the idle/busy mix moves the all-windows figure.

**Hard constraints,** each "pass", "fail" or "unknown", with evidence:
- run_passed: every run of the image passed (run_ab outcome);
- no_resets_or_panics: run.json's serial panics/resets, or panic and reset banners in the log;
- no_disconnects: the final APP status disconnects=0 and no disconnect lines; for a mesh, no
  parent disconnects;
- load_complete: every HTTP request succeeded;
- latency_vs_baseline: hello p50/p90 within --latency-tol (and --latency-slack-ms) of the
  baseline, and blob throughput no worse than --throughput-tol below it;
- mesh_delivery: root received / non-root sent >= --min-delivery;
- model_covers_run: no state the run spends time in has a null coefficient.

**Verdict.**
- The score counts only if every constraint passes; "unknown" counts as not passing.
- With a baseline (which must itself pass), the energy change in percent gives: "better" /
  "worse" beyond --threshold-pct, else "same".
- Otherwise "no-score", with the constraints that blocked it.
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as pt_model  # noqa: E402
import pwrlog  # noqa: E402

PANIC = re.compile(r"Guru Meditation|panic|abort\(\)|Backtrace:|rst:0x[0-9a-f]+ \((?!POWERON)")
BUSY_TX = 20


class Run:
    """One image's evidence from a run directory."""

    def __init__(self, label):
        self.label = label
        self.nodes = {}           # node name -> [PwrWindow] (boot window dropped)
        self.outcomes = []        # run_ab outcomes
        self.records = []         # run.json dicts
        self.serial_text = {}     # node -> text
        self.kind = "station"

    @property
    def windows(self):
        return [w for ws in self.nodes.values() for w in ws]


def _windows(text):
    log = pwrlog.parse(text.splitlines())
    return log.windows[1:]


def load_run(path, image=None):
    path = Path(path)
    if path.is_file():
        return _load_sections(path, image)
    subdirs = sorted(d for d in path.iterdir() if d.is_dir() and (d / "serial.log").exists())
    if subdirs:
        images = sorted({d.name.rsplit("-", 1)[-1] for d in subdirs})
        if image is None and len(images) > 1:
            raise SystemExit(f"{path} holds images {images}; pick one with --image")
        image = image or images[0]
        run = Run(f"{path.name}:{image}")
        for d in subdirs:
            if d.name.rsplit("-", 1)[-1] != image:
                continue
            text = (d / "serial.log").read_text(errors="replace")
            run.serial_text[d.name] = text
            run.nodes[d.name] = _windows(text)
            if (d / "run.json").exists():
                record = json.loads((d / "run.json").read_text())
                run.records.append(record)
                run.outcomes.append(record.get("outcome"))
        return run
    logs = sorted(path.glob("*.log"))
    mesh = [p for p in logs if re.search(r"root|child|node", p.name)]
    if mesh:
        if image:
            mesh = [p for p in mesh if p.name.startswith(image)]
        run = Run(f"{path.name}:{image or 'mesh'}")
        run.kind = "mesh"
        for p in mesh:
            text = p.read_text(errors="replace")
            run.serial_text[p.stem] = text
            run.nodes[p.stem] = _windows(text)
        return run
    pwr = [p for p in logs if "pwr" in p.name]
    if len(pwr) == 1:
        return _load_sections(pwr[0], image)
    raise SystemExit(f"{path}: not a run_ab directory, mesh run or PWR fixture")


def _load_sections(path, image):
    sections, name = {}, None
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("# "):
            name = line[2:].strip()
            sections[name] = []
        elif name is not None:
            sections[name].append(line)
    if not sections:
        sections = {"run": path.read_text(errors="replace").splitlines()}
    if image is None and len(sections) > 1:
        raise SystemExit(f"{path} holds sections {sorted(sections)}; pick one with --image")
    image = image or next(iter(sections))
    run = Run(f"{path.parent.name}:{image}")
    text = "\n".join(sections[image])
    run.serial_text[image] = text
    run.nodes[image] = _windows(text)
    summary = path.parent / (path.stem.replace("-pwr", "-summary") + ".json")
    if summary.exists():
        data = json.loads(summary.read_text())
        run.outcomes = [r["outcome"] for r in data.get("runs", []) if r.get("image") == image]
    return run


# ---- energy -----------------------------------------------------------------------------------

def energy(run, m):
    def per_hour(ws):
        if not ws:
            return None
        e = sum(m.window_mJ(w)[0] for w in ws)
        s = sum(w.win_ms for w in ws) / 1000
        return round(e / s * 3600 / 1000, 3)            # J per hour
    out = {"windows": len(run.windows), "seconds": round(sum(w.win_ms for w in run.windows) / 1000, 1)}
    nodes = {}
    for name, ws in run.nodes.items():
        idle = [w for w in ws if w.num("tx") < BUSY_TX]
        busy = [w for w in ws if w.num("tx") >= BUSY_TX]
        nodes[name] = {"J_per_h": per_hour(ws), "idle_J_per_h": per_hour(idle), "busy_J_per_h": per_hour(busy),
                       "windows": len(ws), "busy_windows": len(busy)}
    if run.kind == "mesh":
        out["nodes"] = nodes
        values = [n["J_per_h"] for n in nodes.values() if n["J_per_h"] is not None]
        out["J_per_h"] = round(sum(values), 3) if values else None
    else:
        ws = run.windows
        out["J_per_h"] = per_hour(ws)
        out["idle_J_per_h"] = per_hour([w for w in ws if w.num("tx") < BUSY_TX])
        out["busy_J_per_h"] = per_hour([w for w in ws if w.num("tx") >= BUSY_TX])
    return out


# ---- constraints ------------------------------------------------------------------------------

def check(name, status, evidence):
    return {"name": name, "status": status, "evidence": evidence}


def constraints(run, m, baseline=None, args=None):
    out = []
    # run_passed
    if run.outcomes:
        bad = [o for o in run.outcomes if o != "passed"]
        out.append(check("run_passed", "fail" if bad else "pass", f"outcomes {run.outcomes}"))
    elif run.kind == "mesh":
        out.append(check("run_passed", "pass" if run.windows else "fail",
                         f"{len(run.windows)} PWR windows over {len(run.nodes)} nodes (mesh runs have no run_ab outcome)"))
    else:
        out.append(check("run_passed", "unknown", "no run_ab outcome for this run"))
    # resets and panics
    panic_lines = [line.strip() for text in run.serial_text.values() for line in text.splitlines() if PANIC.search(line)]
    recorded = [r.get("serial", {}) for r in run.records]
    resets = sum(int(s.get("resets", 0) or 0) for s in recorded)
    panics = sum(len(s.get("panics", []) or []) for s in recorded)
    if run.records or run.kind == "mesh":
        bad = resets or panics or panic_lines
        out.append(check("no_resets_or_panics", "fail" if bad else "pass",
                         f"run.json resets {resets}, panics {panics}; panic/reset lines in log: {panic_lines[:3]}"))
    else:
        out.append(check("no_resets_or_panics", "unknown" if not panic_lines else "fail",
                         f"no run.json (only PWR lines kept); panic/reset lines in log: {panic_lines[:3]}"))
    # disconnects
    if run.kind == "mesh":
        lost = [line.strip() for text in run.serial_text.values() for line in text.splitlines()
                if "parent disconnected" in line]
        out.append(check("no_disconnects", "fail" if lost else "pass", f"parent disconnects: {len(lost)} {lost[:2]}"))
    elif run.records:
        finals = [int(r.get("final_status", {}).get("disconnects", -1)) for r in run.records]
        lines = sum(len(r.get("serial", {}).get("disconnect_lines", []) or []) for r in run.records)
        bad = any(f != 0 for f in finals) or lines
        out.append(check("no_disconnects", "fail" if bad else "pass",
                         f"final status disconnects {finals}, disconnect lines {lines}"))
    else:
        out.append(check("no_disconnects", "unknown", "no run.json"))
    # load
    loads = [r.get("load") for r in run.records if r.get("load")]
    if loads:
        failures = sum(l[k]["failure_count"] for l in loads for k in ("hello", "blob", "echo", "delay") if k in l)
        short = [(k, l[k]["ok"], l[k]["requests"]) for l in loads for k in ("hello", "blob", "echo", "delay")
                 if k in l and l[k]["ok"] != l[k]["requests"]]
        out.append(check("load_complete", "fail" if failures or short else "pass",
                         f"failures {failures}, incomplete {short}"))
    elif run.kind == "mesh":
        out.append(check("load_complete", "pass", "mesh run: see mesh_delivery"))
    else:
        out.append(check("load_complete", "unknown", "no load record"))
    # latency against the baseline
    if run.kind != "mesh":
        out.append(latency(run, baseline, args))
    # mesh delivery
    if run.kind == "mesh":
        sent = received = 0
        for name, text in run.serial_text.items():
            status = [line for line in text.splitlines() if "APP status" in line]
            if not status:
                continue
            kv = dict(re.findall(r"(\w+)=(\S+)", status[-1]))
            if kv.get("root") == "1":
                received += int(kv.get("received", 0))
            else:
                sent += int(kv.get("sent", 0))
        ratio = received / sent if sent else None
        ok = ratio is not None and ratio >= args.min_delivery
        out.append(check("mesh_delivery", "pass" if ok else ("unknown" if ratio is None else "fail"),
                         f"root received {received} of {sent} sent ({ratio if ratio is None else round(ratio, 4)}; "
                         f"need >= {args.min_delivery})"))
    # model coverage
    used = {"i_rf_mA": any(w.num("rf_on_ms") for w in run.windows),
            "i_ls_mA": any(w.second("ls") for w in run.windows),
            "i_cpu_mA": any(w.win_ms - w.num("rf_on_ms") - w.second("ls") > 0 for w in run.windows),
            "q_wake_uC": any(w.num("wake") for w in run.windows),
            "i_tx_mA": any(w.num("txair_us") for w in run.windows)}
    holes = [k for k, v in used.items() if v and k in m.missing]
    out.append(check("model_covers_run", "fail" if holes else "pass",
                     f"model {m.id}: states with no coefficient: {holes or 'none'}"))
    return out


def _latency_stats(run):
    p50 = [r["load"]["hello"]["latency"]["p50_ms"] for r in run.records if r.get("load", {}).get("hello", {}).get("latency")]
    p90 = [r["load"]["hello"]["latency"]["p90_ms"] for r in run.records if r.get("load", {}).get("hello", {}).get("latency")]
    tput = [r["load"]["blob"]["throughput_kib_s"]["mean"] for r in run.records
            if r.get("load", {}).get("blob", {}).get("throughput_kib_s")]
    if not p50:
        return None
    return {"hello_p50_ms": statistics.median(p50), "hello_p90_ms": statistics.median(p90),
            "blob_kib_s": statistics.median(tput) if tput else None}


def latency(run, baseline, args):
    mine = _latency_stats(run)
    if baseline is None:
        return check("latency_vs_baseline", "unknown", "no baseline given")
    theirs = _latency_stats(baseline)
    if mine is None or theirs is None:
        return check("latency_vs_baseline", "unknown", f"no latency record (candidate {mine}, baseline {theirs})")
    tol, slack = args.latency_tol, args.latency_slack_ms
    problems = []
    for key in ("hello_p50_ms", "hello_p90_ms"):
        bound = theirs[key] * (1 + tol) + slack
        if mine[key] > bound:
            problems.append(f"{key} {mine[key]} > {round(bound, 1)}")
    if mine["blob_kib_s"] is not None and theirs["blob_kib_s"] is not None:
        floor = theirs["blob_kib_s"] * (1 - args.throughput_tol)
        if mine["blob_kib_s"] < floor:
            problems.append(f"blob {mine['blob_kib_s']} KiB/s < {round(floor, 1)}")
    return check("latency_vs_baseline", "fail" if problems else "pass",
                 f"candidate {mine}, baseline {theirs}; " + ("; ".join(problems) or "within bounds"))


# ---- verdict ----------------------------------------------------------------------------------

def score(candidate, baseline, m, args):
    cand_checks = constraints(candidate, m, baseline, args)
    result = {"model": m.id, "model_calibrated": not m.id.startswith("nominal"),
              "candidate": {"run": candidate.label, "energy": energy(candidate, m), "constraints": cand_checks}}
    blocked = [c["name"] for c in cand_checks if c["status"] != "pass"]
    if baseline is not None:
        base_checks = constraints(baseline, m, None, args)
        base_checks = [c for c in base_checks if c["name"] != "latency_vs_baseline"]
        result["baseline"] = {"run": baseline.label, "energy": energy(baseline, m), "constraints": base_checks}
        blocked += [f"baseline:{c['name']}" for c in base_checks if c["status"] != "pass"]
    cand_e = result["candidate"]["energy"]["J_per_h"]
    if blocked or cand_e is None:
        result["verdict"] = "no-score"
        result["blocked_by"] = blocked or ["no PWR windows"]
        result["score_J_per_h"] = None
        return result
    result["score_J_per_h"] = cand_e
    if baseline is not None:
        base_e = result["baseline"]["energy"]["J_per_h"]
        delta = 100 * (cand_e - base_e) / base_e
        result["delta_pct"] = round(delta, 2)
        result["verdict"] = "better" if delta < -args.threshold_pct else "worse" if delta > args.threshold_pct else "same"
    else:
        result["verdict"] = "scored"
    return result


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("candidate")
    p.add_argument("--baseline")
    p.add_argument("--model", help="coefficients file (default models/nominal-v0.json)")
    p.add_argument("--image", help="image name in the candidate (and baseline, unless --baseline-image)")
    p.add_argument("--baseline-image")
    p.add_argument("--latency-tol", type=float, default=0.25)
    p.add_argument("--latency-slack-ms", type=float, default=20.0)
    p.add_argument("--throughput-tol", type=float, default=0.25)
    p.add_argument("--min-delivery", type=float, default=0.95)
    p.add_argument("--threshold-pct", type=float, default=2.0)
    p.add_argument("--json", help="write the verdict here")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    m = pt_model.Model.load(args.model)
    candidate = load_run(args.candidate, args.image)
    baseline = load_run(args.baseline, args.baseline_image or args.image) if args.baseline else None
    result = score(candidate, baseline, m, args)
    text = json.dumps(result, indent=1)
    if args.json:
        Path(args.json).write_text(text + "\n")
    print(text)
    return 0 if result["verdict"] != "no-score" else 3


if __name__ == "__main__":
    sys.exit(main())
