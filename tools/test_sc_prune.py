# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""oracle/rv32/sc_pipeline.py prune: the stored cases are found before the in-domain twins
targets._w49_stub_domain appends after all of a body's cases, a labelled stored case is credited
with its twin's edges, and a builder base (header_base) is kept (C3 snowball 07). Hermetic: prune and its two helpers are taken from the
source by name, so no emulator or archive is needed."""
import ast
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "oracle/rv32/sc_pipeline.py").read_text()


def _functions(*names):
    tree = ast.parse(SRC)
    mod = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names],
                     type_ignores=[])
    ns = {"json": json, "Path": Path}
    exec(compile(mod, "sc_pipeline.py", "exec"), ns)
    return ns


NS = _functions("prune", "load_chains", "write_stored")


def case(args, edges=None, label=None):
    c = {"args": args, "edges": edges or {}}
    if label:
        c["beyond_domain"] = label
    return c


def stored(regs, cid):
    return {"regs": [hex(r) for r in regs], "arity": len(regs), "chain_id": cid, "step": 0}


class Prune(unittest.TestCase):
    def run_prune(self, cases, stored_cases):
        with tempfile.TemporaryDirectory() as d:
            path, edges = Path(d) / "B.json", Path(d) / "B.edges.json"
            chains = {c["chain_id"]: [{"n": i}] for i, c in enumerate(stored_cases)}
            NS["write_stored"](path, {"body": "B", "cases": stored_cases}, chains)
            edges.write_text(json.dumps({"cases": cases}))
            NS["prune"](path, edges)
            data = json.loads(path.read_text())
            return [c["chain_id"] for c in data["cases"]], sorted(NS["load_chains"](data))

    def test_twins_after_the_stored_cases(self):
        # base: 2 cases, one labelled; stored: 3 (the 2nd adds nothing new); then the base twin
        cases = [case([1], {"0x10": ["0x12"]}), case([2], label="stub"),
                 case([9], {"0x20": ["0x22"]}), case([9], {"0x10": ["0x12"]}), case([8], {"0x30": ["0x34"]}),
                 case([2], {"0x40": ["0x44"]})]
        kept, chains = self.run_prune(cases, [stored([9], "a"), stored([9], "b"), stored([8], "c")])
        self.assertEqual(kept, ["a", "c"])
        self.assertEqual(chains, ["a", "c"])

    def test_twin_edges_already_covered(self):
        # the base case's twin covers what a stored case reaches: that stored case goes
        cases = [case([2], label="stub"), case([9], {"0x40": ["0x44"]}), case([2], {"0x40": ["0x44"]})]
        kept, _ = self.run_prune(cases, [stored([9], "a")])
        self.assertEqual(kept, [])

    def test_labelled_stored_case_uses_its_twin(self):
        # stored case "b" is labelled; its twin (the last case) reaches a new edge, so "b" stays
        cases = [case([1], {"0x10": ["0x12"]}), case([9], {"0x20": ["0x22"]}), case([7], label="stub"),
                 case([7], {"0x50": ["0x54"]})]
        kept, _ = self.run_prune(cases, [stored([9], "a"), stored([7], "b")])
        self.assertEqual(kept, ["a", "b"])

    def test_builder_bases_are_kept(self):
        # "b" adds no edge of its own (cases derived from it come earlier), but it is a builder base
        cases = [case([1], {"0x10": ["0x12"]}), case([9], {"0x10": ["0x12"]}), case([7], {"0x10": ["0x12"]})]
        base = dict(stored([7], "b"), header_base=True)
        kept, _ = self.run_prune(cases, [stored([9], "a"), base])
        self.assertEqual(kept, ["b"])

    def test_mismatch_fails_closed(self):
        cases = [case([1]), case([5]), case([6])]
        with self.assertRaises(SystemExit):
            self.run_prune(cases, [stored([9], "a"), stored([6], "b")])


if __name__ == "__main__":
    unittest.main()
