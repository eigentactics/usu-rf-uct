#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Tier 1: the C3 coverage table in README.md is a recount of ledger/esp32c3.json."""
import collections
import json
import re
import unittest
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import c3_dispositions  # noqa: E402
finally:
    sys.path.pop(0)

# The C3 table's numeric columns, in order (the last cell is "both / sites"). `strong` and `partial`
# count only bodies with an in-domain caller: a body whose terminal disposition is no-c3-caller or
# disabled-by-esp-idf keeps its graded strength in the ledger, but when that is strong or partial it
# is counted in the "not in the default domain" column instead (coordinator's revised A-1222-full N
# ruling, 2026-12-22; tools/c3_dispositions.py). none, unreproduced and revoked count every body.
# "dead" (owner, 2026-12-23) takes the candidates whose terminal disposition is no-c3-caller or
# superseded-by-esp-idf out of "candidate": no ESP-IDF build of a C3 app can reach them.
COLUMNS = ("bodies", "whole", "candidate", "dead", "strong", "partial", "none", "unreproduced", "revoked", "not-default")
ROW = re.compile(r"(?m)^\| (lib\w+) \| " + r" \| ".join([r"([\d,]+)"] * len(COLUMNS)) + r" \| ([\d,]+) / ([\d,]+) \|$")


def recount():
    rows = collections.defaultdict(collections.Counter)
    ledger = json.loads((REPO / "ledger/esp32c3.json").read_text())
    table = c3_dispositions.load(REPO)
    not_default = c3_dispositions.not_default_keys(ledger, table)
    dead = c3_dispositions.dead_keys(ledger, table)
    for key, entry in ledger["entries"].items():
        r = rows[Path(entry.get("archive", "libnet80211.a")).name[:-2]]
        r["bodies"] += 1
        r["dead" if entry["coverage"] == "candidate" and key in dead else entry["coverage"]] += 1
        strength = str(entry.get("evidence_strength"))
        r["not-default" if key in not_default and strength in ("strong", "partial") else strength] += 1
        if "/" in str(entry.get("branch_coverage", "")):
            both, total = map(int, entry["branch_coverage"].split("/"))
            r["both"] += both
            r["sites"] += total
    return rows


def section(heading):
    """README text from HEADING to the next heading of the same or a higher level (other targets have their own)."""
    text = (REPO / "README.md").read_text()
    start = text.index(heading)
    level = len(heading) - len(heading.lstrip("#"))
    nxt = re.search(r"(?m)^#{1,%d} " % level, text[start + len(heading):])
    return text[start: start + len(heading) + nxt.start()] if nxt else text[start:]


def num(text):
    return int(text.strip("* ").replace(",", ""))


class ReadmeFigures(unittest.TestCase):
    def test_coverage_table_matches_the_ledger(self):
        rows = recount()
        text = section("### Coverage and evidence (ESP32-C3")
        table = ROW.findall(text)
        self.assertEqual({t[0] for t in table}, set(rows))
        for name, *cells in table:
            r = rows[name]
            self.assertEqual([num(c) for c in cells], [r[c] for c in COLUMNS] + [r["both"], r["sites"]], name)
        total = re.search(r"(?m)^\| \*\*Total\*\* \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", text)
        self.assertEqual([num(c) for c in total.groups()],
                         [sum(r[c] for r in rows.values()) for c in ("bodies", "whole", "candidate", "dead")])

    def test_no_whole_body_is_dead(self):
        # A reach receipt shows a real caller, so a whole body with a dead disposition means one of the
        # two is wrong (owner, 2026-12-23: the Dead column).
        ledger = json.loads((REPO / "ledger/esp32c3.json").read_text())
        dead = c3_dispositions.dead_keys(ledger, c3_dispositions.load(REPO))
        self.assertEqual(sorted(k for k in dead if ledger["entries"][k]["coverage"] == "whole"), [])

    def test_status_row_states_the_ledger_counts(self):
        rows = recount()
        whole = sum(r["whole"] for r in rows.values())
        candidate = sum(r["candidate"] for r in rows.values())
        dead = sum(r["dead"] for r in rows.values())
        status = next(l for l in (REPO / "README.md").read_text().splitlines() if l.startswith("| ESP32-C3 |"))
        self.assertIn(f"{whole:,} are `whole`", status)
        self.assertIn(f"{candidate:,} are `candidate`", status)
        self.assertIn(f"{dead:,} are dead code", status)

    def test_status_row_states_the_receipt_counts(self):
        receipts = [json.loads(p.read_text()) for p in (REPO / "ledger/receipts/esp32c3").glob("*.json")]
        historical = sum(bool(r.get("historical")) for r in receipts)
        status = next(l for l in (REPO / "README.md").read_text().splitlines() if l.startswith("| ESP32-C3 |"))
        self.assertIn(f"{len(receipts) - historical:,} have committed raw per-body grading receipts", status)
        self.assertIn(f"{historical:,} are explicitly marked historical", status)

    def test_status_row_does_not_claim_more_than_the_ledger(self):
        # Claims audit 2026-12-06 (README R1, R2): the row may say every body passes, or that every
        # archive body has C, only while the ledger agrees. A lane row restored from an older README
        # during a merge would bring the old sentences back; this fails instead.
        entries = json.loads((REPO / "ledger/esp32c3.json").read_text())["entries"].values()
        status = next(l for l in (REPO / "README.md").read_text().splitlines() if l.startswith("| ESP32-C3 |"))
        if any(e.get("evidence_strength") not in ("strong", "partial") for e in entries):
            self.assertNotRegex(status, r"(?i)\ball [\d,]+ ledger bodies pass")
            self.assertNotRegex(status, r"(?i)pass(es)? (its|their) RV32 oracle")
        # 17 archives are pinned (libble_mesh twice) and 38 archive bodies have no entry (archive_bodies.py).
        self.assertNotRegex(status, r"(?i)every body of \d+ pinned archives")

    def test_s3_row_carries_the_deployment_verdict(self):
        # docs/esp32s3-deployment.md says not to ship our S3 Wi-Fi MAC; the README must say so and link it.
        deployment = (REPO / "docs/esp32s3-deployment.md").read_text()
        if "Do not ship our S3 Wi-Fi MAC" in deployment:
            status = next(l for l in (REPO / "README.md").read_text().splitlines() if l.startswith("| ESP32-S3 |"))
            self.assertIn("do not ship our S3 Wi-Fi MAC", status)
            self.assertIn("docs/esp32s3-deployment.md", status)


class S3Figures(unittest.TestCase):
    STRENGTHS = ("strong", "survivors-pending", "provisional", "fixture-held")

    def recount(self):
        rows = collections.defaultdict(collections.Counter)
        for entry in json.loads((REPO / "ledger/esp32s3.json").read_text())["entries"].values():
            if "revoked" in entry:
                continue
            r = rows[Path(entry["archive"]).name[:-2]]
            r["entries"] += 1
            r[entry["evidence_strength"]] += 1
            r["whole"] += entry["coverage"] == "whole"
        return rows

    def test_s3_table_matches_the_ledger(self):
        rows = self.recount()
        section_text = section("### Evidence (ESP32-S3")
        table = re.findall(r"(?m)^\| (lib\w+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", section_text)
        self.assertEqual({t[0] for t in table}, set(rows))
        for name, *cells in table:
            r = rows[name]
            self.assertEqual([int(c) for c in cells], [r["entries"], *(r[s] for s in self.STRENGTHS), r["whole"]], name)
        self.assertEqual(sum(sum(r[s] for s in self.STRENGTHS) for r in rows.values()),
                         sum(r["entries"] for r in rows.values()), "a strength the table does not show")
        total = re.search(r"(?m)^\| \*\*Total\*\* \| \*\*(\d+)\*\* \| \*\*(\d+)\*\* \|", section_text)
        self.assertEqual([int(x) for x in total.groups()], [sum(r["entries"] for r in rows.values()),
                                                            sum(r["strong"] for r in rows.values())])

    def test_s3_status_row(self):
        rows = self.recount()
        status = next(l for l in (REPO / "README.md").read_text().splitlines() if l.startswith("| ESP32-S3 |"))
        n = sum(r["entries"] for r in rows.values())
        whole = sum(r["whole"] for r in rows.values())
        self.assertIn(f"{n} S3 ledger entries, {whole} `whole`", status)
        self.assertIn(f"{n - whole} `candidate`", status)
        self.assertIn(f"{sum(r['strong'] for r in rows.values())} `strong`", status)
        self.assertIn(f"{sum(r['fixture-held'] for r in rows.values())} `fixture-held`", status)


class C3RustFigures(unittest.TestCase):
    def test_status_row_matches_ledger(self):
        ledger = json.loads((REPO / "ledger/esp32c3-rust.json").read_text())
        coverage = collections.Counter(e["coverage"] for e in ledger["entries"].values())
        strengths = collections.Counter(e["evidence_strength"] for e in ledger["entries"].values())
        row = next(line for line in (REPO / "README.md").read_text().splitlines()
                   if line.startswith("| ESP32-C3 Rust pilot |"))
        self.assertIn(f"{coverage['candidate']} `candidate`", row)
        self.assertIn(f"{strengths['strong']} `strong`", row)
        self.assertIn(f"{coverage['whole']} `whole`", row)


class EFR32MG21Figures(unittest.TestCase):
    def test_status_row_matches_ledger(self):
        ledger = json.loads((REPO / "ledger/efr32mg21.json").read_text())
        coverage = collections.Counter(e["coverage"] for e in ledger["entries"].values())
        strengths = collections.Counter(e["evidence_strength"] for e in ledger["entries"].values())
        row = next(line for line in (REPO / "README.md").read_text().splitlines()
                   if line.startswith("| EFR32MG21 ("))
        self.assertIn(f"{coverage['candidate']} `candidate`", row)
        self.assertIn(f"{strengths['fixture-held']} `fixture-held`", row)
        self.assertIn(f"{coverage['whole']} `whole`", row)
        self.assertIn(f"{len(ledger['data_entries'])} data sections", row)

    def test_status_row_points_at_the_conditions_behind_strong(self):
        # Claims audit 2026-12-06 (EFR32 E3, E5): on this target `strong` has its own definition (review
        # verdicts for one linked firmware, one emulator, sources by the fixture author), stated in the
        # README's "Evidence (EFR32MG21)" section. The row must point there, and must not credit the
        # firmware relinks, which cannot be reproduced from this repository. A row restored from an
        # older README during a merge fails here instead of dropping the scope silently.
        readme = (REPO / "README.md").read_text()
        row = next(line for line in readme.splitlines() if line.startswith("| EFR32MG21 ("))
        self.assertIn("### Evidence (EFR32MG21", readme)
        self.assertIn('"Evidence (EFR32MG21)"', row)
        self.assertNotIn("and their firmware relinks", row)


if __name__ == "__main__":
    unittest.main()
