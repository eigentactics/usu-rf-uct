# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""graded_built_audit --static flash, ROM-table slots: the btdm_flash C calls only slots the shim fills.

Rulings #1307 and #1309. Both mutant directions must fail: a source moved to an empty slot, and a
shim that drops a slot a real source calls. No build is needed; where gcc -E is missing the
raw-text path and the evaluator are still tested and the real-tree check says why it skipped.
"""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

_saved_path = list(sys.path)
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import graded_built_audit as audit
    import rom_table_slots as slots
finally:
    sys.path[:] = _saved_path

ROOT = slots.ROOT
SHIM = ROOT / "targets/esp32c3/baseline/main/btdm_flash_rom_tables.c"
# A real btdm_flash source with a plain constant reference: r_plf_funcs_p[47], the slot the shim
# fills with r_emi_get_mem_addr_by_offset.
SOURCE = "targets/esp32c3/baseline/main/rate_helpers/coex_lld_scan_stop.c"
SLOT47 = "    [47] = (void *)r_emi_get_mem_addr_by_offset, /* 0x40000ccc r_emi_get_mem_addr_by_offset */\n"


def flash(**slot_args):
    return audit.audit_static(audit.ledger_entries(), True, audit.CMAKE.read_text(), **slot_args)


def empty_plf_index(table="r_plf_funcs_p"):
    """The first slot of `table` the shim leaves empty: a hole inside it where there is one
    (r_ip_funcs_p has six), else the first slot past its end (r_plf_funcs_p is full)."""
    filled = slots.shim_slots()
    return next(i for i in range(1, 4096) if (table, 4 * i) not in filled)


class ConstEvalTest(unittest.TestCase):
    def test_whitelisted_expressions(self):
        cases = {"52": 52, "208 / 4": 52, "1512 / sizeof(void *)": 378, "1512u / 4U": 378,
                 "(4096 - 1672) / 4": 606, "0x10 << 2": 64, "-7 / 2": -3, "7 % -3": 1,
                 "1 ? 30 : 28": 30, "(unsigned)12 / sizeof(uint32_t)": 3, "!0 + ~0": 0,
                 "3 > 2 && 1 || 0": 1}
        for text, value in cases.items():
            self.assertEqual(slots.const_eval(text), value, text)
        self.assertEqual(slots.const_eval("SLOT_MUL + 1", {"SLOT_MUL": 231}), 232)

    def test_rejects_anything_else(self):
        for text in ("slot", "f(1)", "__import__('os').system('true')", "a.b", "1 +", "1 / 0", "x[1]",
                     "\"s\"", "1 ? 2", "(1", "1 << 99999"):
            with self.assertRaises(slots.NotConstant, msg=text):
                slots.const_eval(text)

    def test_arms_and_constant_variables(self):
        self.assertEqual(slots.index_values("subevent <= 239 ? 39 : 40"), [("then", 39), ("else", 40)])
        self.assertEqual(slots.index_values("in_sync != 0 ? 30 : 28"), [("then", 30), ("else", 28)])
        self.assertEqual(slots.index_values("slot", {}, {"slot": [51, 54, 51]}), [("slot=51", 51), ("slot=54", 54)])
        self.assertEqual(slots.index_values("slot + n", {}, {"slot": [1]}), [(None, None)])
        text = "unsigned a; a = 5; if (x) a = 204 / 4; unsigned b = 3; b += 1; unsigned c = 1; g(&c); d = e;"
        self.assertEqual(slots.constant_variables(text, {}), {"a": [5, 51]})

    def test_named_constants(self):
        text = "enum { A = 908 / 4, B, C = A + 2 }; enum { D = 1 }; enum { D = 2 }; static const unsigned E = 3 * 4;"
        self.assertEqual(slots.named_constants(text), {"A": 227, "B": 228, "C": 229, "E": 12})


class ReferenceFormsTest(unittest.TestCase):
    def refs(self, text):
        found, opaque = slots.unit_refs(slots.strip_c(text))
        return [(t, i.strip(), f) for _, t, i, f in found], [s for _, _, s in opaque]

    def test_forms(self):
        text = """
        extern void **r_plf_funcs_p, **r_ip_funcs_p, **r_modules_funcs_p;
        static void **plf_table(void) { return *(void **volatile *)&r_plf_funcs_p; }
        static void *entry(void ***table, unsigned off) { void **e = *(void **volatile *)table; return e[off / 4u]; }
        static void *ip_at(unsigned slot) { return ((void *volatile *)r_ip_funcs_p)[slot]; }
        void f(void) {
            ((fn)r_plf_funcs_p[208 / 4])();                     // direct
            ((fn)((void *volatile *)r_ip_funcs_p)[12])();       // cast
            x = *(const fn *)((const uint8_t *)r_ip_funcs_p + 1992);  // byte
            y = ((const uint8_t *)r_ip_funcs_p)[3];             // a byte read: opaque
            void **m = r_modules_funcs_p;
            ((fn)m[50])();                                      // alias
            ((fn)plf_table()[2])();                             // accessor
            ((fn)entry(&r_ip_funcs_p, 612))();                  // helper, table parameter
            ((fn)ip_at(7))();                                   // helper, slot parameter
            r_ip_funcs_p[1] = (void *)g;                        // store
            if (r_plf_funcs_p == 0) return;                     // NULL check
            h(r_plf_funcs_p);                                   // opaque
            "r_plf_funcs_p[9]";                                 // string: ignored
        }"""
        found, opaque = self.refs(text)
        self.assertEqual(sorted(found), sorted([
            ("r_plf_funcs_p", "208 / 4", "direct"), ("r_ip_funcs_p", "12", "cast"),
            ("r_ip_funcs_p", "1992", "byte"), ("r_modules_funcs_p", "50", "alias m"),
            ("r_plf_funcs_p", "2", "accessor"), ("r_ip_funcs_p", "(612) / 4u", "helper entry"),
            ("r_ip_funcs_p", "(7)", "helper ip_at"), ("r_ip_funcs_p", "1", "store")]))
        # A byte read of the table and a pass to an unknown function are opaque: pinned, not guessed.
        self.assertEqual(opaque, ["y = ((const uint8_t *)r_ip_funcs_p)[3]", "h(r_plf_funcs_p)"])

    def test_helper_call_sites_replace_the_body_only_when_every_use_is_a_call(self):
        helper = "static void *at(unsigned s) { return r_ip_funcs_p[s]; }\n"
        found, _ = self.refs("static void *at(unsigned s);\nvoid f(void) { ((fn)at(7))(); }\n" + helper)
        self.assertEqual(found, [("r_ip_funcs_p", "(7)", "helper at")])  # the prototype is not a call
        for rest in ("", "void *p = (void *)at;\n", "void g(void) { ((fn)at(7))(); h(at); }\n"):
            found, _ = self.refs(helper + rest)  # unused, or its address escapes: the body stays
            self.assertIn(("r_ip_funcs_p", "s", "direct"), found, rest)

    def test_alias_scope_ends_at_reassignment(self):
        found, _ = self.refs("void f(void) { void **t = r_ip_funcs_p; a = t[1]; t = other; b = t[2]; }")
        self.assertEqual(found, [("r_ip_funcs_p", "1", "alias t")])


class RawTextTest(unittest.TestCase):
    """The fallback when no preprocessor is available (or it fails on a file): always exercised."""
    def test_raw_text_resolves_and_counts_the_fallback(self):
        text = (ROOT / SOURCE).read_text()
        refs, fallbacks, compiler = slots.table_refs([SOURCE], compiler=None)
        self.assertIsNone(compiler)
        self.assertEqual(fallbacks, [SOURCE])
        self.assertIn(("r_plf_funcs_p", 188), {(r["table"], r["offset"]) for r in refs})
        macro = "#define AT(off) r_plf_funcs_p[(off) / 4u]\n#if 0\n#include <nothing.h>\n#endif\n" + text
        refs, fallbacks, _ = slots.table_refs([SOURCE], override={SOURCE: macro}, compiler=None)
        self.assertEqual(fallbacks, [SOURCE])
        self.assertIn("r_plf_funcs_p[(off) / 4u]", [r["expression"] for r in refs if r["offset"] is None])

    def test_raw_text_mutant_still_fails(self):
        index = empty_plf_index()
        mutant = (ROOT / SOURCE).read_text().replace("r_plf_funcs_p[47]", f"r_plf_funcs_p[{index}]", 1)
        refs, _, _ = slots.table_refs([SOURCE], override={SOURCE: mutant}, compiler=None)
        found = slots.slot_findings(refs, slots.shim_slots())
        self.assertEqual([(r["table"], r["offset"]) for r in found["empty_slot"]], [("r_plf_funcs_p", 4 * index)])


class MutantTest(unittest.TestCase):
    """The audit on the repository tree with one file replaced, through audit_static."""
    def test_source_moved_to_an_empty_slot_fails(self):
        # r_ip_funcs_p[430] (filled) moved to the first hole in the ip table (slot 7 today).
        index = empty_plf_index("r_ip_funcs_p")
        self.assertLess(index, 600)
        text = (ROOT / SOURCE).read_text()
        self.assertEqual(text.count("r_ip_funcs_p[430]"), 1)
        mutant = text.replace("r_ip_funcs_p[430]", f"r_ip_funcs_p[{index}]")
        self.assertFalse(flash(override={SOURCE: text})["found"]["empty_slot"])
        found = flash(override={SOURCE: mutant})["found"]
        self.assertEqual([(f["source"], f["table"], f["offset"]) for f in found["empty_slot"]],
                         [(SOURCE, "r_ip_funcs_p", 4 * index)])
        line = next(n for n, t in enumerate(mutant.split("\n"), 1) if f"[{index}]" in t)
        self.assertEqual(found["empty_slot"][0]["line"], line)
        self.assertIn("empty_slot", audit.FAILING)

    def test_shim_without_a_used_slot_fails(self):
        shim = SHIM.read_text()
        self.assertEqual(shim.count(SLOT47), 1)
        found = flash(shim_text=shim.replace(SLOT47, ""))["found"]
        hits = {(f["source"], f["table"], f["offset"]) for f in found["empty_slot"]}
        self.assertIn((SOURCE, "r_plf_funcs_p", 188), hits)
        self.assertGreater(len(hits), 10)  # r_emi_get_mem_addr_by_offset is called widely
        self.assertEqual({f["offset"] for f in found["empty_slot"]}, {188})

    def test_new_unresolved_reference_fails(self):
        mutant = (ROOT / SOURCE).read_text().replace("r_plf_funcs_p[47]", "r_plf_funcs_p[runtime_slot()]")
        found = flash(override={SOURCE: mutant})["found"]
        before = {(f["source"], f["expression"]) for f in flash()["found"]["unresolved_new"]}  # empty with gcc -E
        self.assertEqual({(f["source"], f["expression"]) for f in found["unresolved_new"]} - before,
                         {(SOURCE, "r_plf_funcs_p[runtime_slot()]")})
        self.assertFalse(found["empty_slot"])

    def test_baseline_count_rise_and_drop(self):
        refs = [{"source": "s.c", "expression": "r_ip_funcs_p[x]", "form": "direct", "offset": None,
                 "table": "r_ip_funcs_p"}] * 2
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base.json"
            base.write_text(json.dumps({"unresolved_count": 1, "unresolved": [
                {"source": "s.c", "expression": "r_ip_funcs_p[x]", "count": 1}]}))
            found = slots.slot_findings(refs, {}, base)
            self.assertEqual([(f["count"], f["baseline"]) for f in found["unresolved_new"]], [(2, 1)])
            base.write_text(json.dumps(slots.baseline_document(refs + refs)))
            found = slots.slot_findings(refs, {}, base)
            self.assertFalse(found["unresolved_new"])
            self.assertIn("lower the baseline", found["slot_notes"][0])

    def test_allowlist_needs_a_reason_and_a_match(self):
        index = empty_plf_index()
        refs = [{"source": SOURCE, "expression": "e", "form": "direct", "offset": 4 * index, "table": "r_plf_funcs_p"}]
        entry = {"source": SOURCE, "table": "r_plf_funcs_p", "offset": 4 * index}
        with tempfile.TemporaryDirectory() as tmp:
            allow = Path(tmp) / "allow.json"
            allow.write_text(json.dumps({"entries": [dict(entry, reason="")]}))
            found = slots.slot_findings(refs, {}, allowlist=allow)
            self.assertEqual(len(found["empty_slot"]), 1)
            self.assertEqual(found["slot_allowlist"][0]["why"], "no written reason")
            allow.write_text(json.dumps({"entries": [dict(entry, reason="never reached in flash builds: ...")]}))
            found = slots.slot_findings(refs, {}, allowlist=allow)
            self.assertEqual((found["empty_slot"], found["slot_allowlist"], len(found["slot_allowed"])), ([], [], 1))
            found = slots.slot_findings([], {}, allowlist=allow)
            self.assertEqual(found["slot_allowlist"][0]["why"], "matches no empty slot")
        self.assertEqual(json.loads(slots.SLOT_ALLOWLIST.read_text())["entries"], [])  # starts empty


class RealTreeTest(unittest.TestCase):
    def test_real_tree_passes(self):
        if slots._compiler() is None:
            self.skipTest("no gcc -E: RawTextTest and ConstEvalTest cover the fallback; the pinned "
                          "baseline is the preprocessed count, so the real tree is not checked here")
        report = flash()
        found, table = report["found"], report["table"]
        self.assertEqual(table["fallbacks"], [])
        for kind in ("empty_slot", "unresolved_new", "slot_allowlist"):
            self.assertEqual(found[kind], [], kind)
        self.assertEqual(found["slot_notes"], [])
        self.assertEqual(table["slots"], len(slots.shim_slots()))
        self.assertGreater(len(found["slot_filled"]), 1900)
        baseline = json.loads(slots.SLOT_BASELINE.read_text())
        self.assertEqual(baseline["unresolved_count"], sum(u["count"] for u in baseline["unresolved"]))
        self.assertEqual(len(found["slot_unresolved"]), baseline["unresolved_count"])

    def test_headers_on_the_include_path_name_no_table_except_via_sources(self):
        # _mentions_table skips sources that cannot yield a reference; it follows includes, so a
        # header that starts naming a table brings its includers back in.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "targets/esp32c3/baseline/main/rate_helpers").mkdir(parents=True)
            (root / "targets/esp32c3/baseline/main/rate_helpers/h.h").write_text("#define AT(i) r_ip_funcs_p[i]\n")
            (root / "a.c").write_text('#include "h.h"\nint f(void) { return 0; }\n')
            (root / "b.c").write_text("int g(void) { return 0; }\n")
            self.assertTrue(slots._mentions_table(root / "a.c", root))
            self.assertFalse(slots._mentions_table(root / "b.c", root))


if __name__ == "__main__":
    unittest.main()
