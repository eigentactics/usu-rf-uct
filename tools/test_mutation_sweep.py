# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import mutation_sweep
from mutation_sweep import (HELPERS, SEMANTIC_MUTATIONS, Unsweepable, body_mutants, body_span,
                            grade_direct, mutants, negated_conditions, resolve_entry, select, semantic_mutants, tally)

TRAMPOLINE = r'''
static unsigned helper_from_a0(unsigned code)
    __asm__("helper_from_a0") __attribute__((used, noinline));

static unsigned helper_from_a0(unsigned code)
{
    return code >> 8;
}

__attribute__((naked))
unsigned tramp(void)
{
    __asm__("tail helper_from_a0");
}

__attribute__((naked))
unsigned external(void)
{
    /* hands off to code in another member */
    __asm__ volatile ("tail elsewhere_impl");
}

__attribute__((naked))
void empty(void)
{
    __asm__("ret");
}

unsigned ordinary(unsigned x)
{
    __asm__ volatile ("nop");
    return x == 3;
}
'''


class MutationSweepTest(unittest.TestCase):
    def test_comments_are_skipped_but_strings_and_code_are_mutated(self):
        source = r'''
int sample(void)
{
    /* block 101 == 202 */
    // line 303 != 404
    const char *text = "string 505 == 606 /* 707 */";
    return 808 == 909;
}
'''
        generated = [mutated for _, mutated in mutants(source, "sample")]

        self.assertTrue(generated)
        self.assertTrue(all("/* block 101 == 202 */" in text for text in generated))
        self.assertTrue(all("// line 303 != 404" in text for text in generated))
        self.assertTrue(any('"string 505 != 606 /* 707 */"' in text
                            for text in generated))
        self.assertTrue(any("return 808 != 909;" in text for text in generated))

    def test_verifier_fingerprint_closes_over_pass_modules_and_target_cases(self):
        fingerprint = mutation_sweep.verifier_fingerprint(
            "oracle/rv32/verify_ble_mesh.py", "is_busy")
        inputs = fingerprint["verifier_inputs"]
        self.assertIn("oracle/rv32/verify_ble_mesh.py", inputs)
        self.assertIn("oracle/rv32/altfill.py", inputs)
        self.assertIn("oracle/rv32/ble_mesh_cases/is_busy.json", inputs)
        self.assertEqual(len(fingerprint["verifier_sha256"]), 64)


class TrampolineTest(unittest.TestCase):
    def test_naked_trampoline_mutates_its_static_target(self):
        self.assertEqual(list(mutants(TRAMPOLINE, "tramp")), [])
        selected, note = body_mutants(TRAMPOLINE, "tramp")
        self.assertIsNone(note)
        labels = [label for label, _ in selected]
        self.assertIn("helper_from_a0:'>>'->'<<'@17", labels)
        self.assertTrue(all(label.startswith("helper_from_a0:") for label in labels))
        self.assertTrue(any("return code << 8;" in text for _, text in selected))

    def test_trampoline_to_another_file_reports_no_mutable_body(self):
        selected, note = body_mutants(TRAMPOLINE, "external")
        self.assertEqual(selected, [])
        self.assertIn("no mutable body", note)
        self.assertIn("elsewhere_impl", note)

    def test_empty_body_reports_no_mutable_body(self):
        selected, note = body_mutants(TRAMPOLINE, "empty")
        self.assertEqual(selected, [])
        self.assertIn("no mutable body", note)

    def test_body_with_c_code_is_not_a_trampoline(self):
        selected, note = body_mutants(TRAMPOLINE, "ordinary")
        self.assertIsNone(note)
        self.assertEqual([label for label, _ in selected],
                         [label for label, _ in mutants(TRAMPOLINE, "ordinary")])

    def test_select_note_is_cleared_by_semantic_mutants(self):
        entry = [("empty asm", "ret", "nop")]
        with mock.patch.dict(SEMANTIC_MUTATIONS, {"empty": entry}):
            selected, note = select(TRAMPOLINE, "empty", semantic_only=False)
        self.assertEqual([label for label, _ in selected], ["empty asm"])
        self.assertIsNone(note)


ENTRIES = r"""
#include <stdint.h>

void clone_body(int x)
{
    if (x == 2) x = 3;
}

uint8_t lmac_flag(void)
{
    return flag == 1;
}

void dotted_part_0(void) __asm__("dotted.part.0");

uint32_t dotted_part_0_impl(void)
    __asm__("dotted.part.0")
    __attribute__((section(".iram1")));

uint32_t dotted_part_0_impl(void)
{
    return reg | 4;
}

static uint32_t stub_impl(uint32_t a0)
    __asm__("stub_impl") __attribute__((used));

__asm__(
    ".pushsection .text.stub,\"ax\",@progbits\n"
    ".globl stub\n"
    "stub:\n"
    "    tail stub_impl\n"
    ".size stub, .-stub\n"
    ".popsection\n"
);

static uint32_t stub_impl(uint32_t a0)
{
    return a0 + 1;
}

__asm__(
    ".globl outside\n"
    "outside:\n"
    "    addi a3, sp, 12\n"
    "    jal ra, extern_helper\n"
    "    ret\n"
    ".size outside, .-outside\n"
);

void hook(void (*cb)(void))
{
    if (cb) cb();
}

void calls_only(void)
{
    first();
    g->field = second();
}

void nothing(int arg)
{
    (void)arg;
}
"""


class EntryResolutionTest(unittest.TestCase):
    def test_clone_suffix_and_member_qualifier_find_the_c_body(self):
        self.assertEqual(resolve_entry(ENTRIES, "clone_body.isra.0"), ("c", "clone_body"))
        self.assertEqual(resolve_entry(ENTRIES, "clone_body.constprop.0.isra.0"), ("c", "clone_body"))
        self.assertEqual(resolve_entry(ENTRIES, "flag@lmac.o", aliases=("lmac_flag",)), ("c", "lmac_flag"))
        self.assertEqual(resolve_entry(ENTRIES, "clone.body"), ("c", "clone_body"))
        selected, note = body_mutants(ENTRIES, "clone_body.constprop.0")
        self.assertIsNone(note)
        self.assertIn("'=='->'!='@11", [label for label, _ in selected])

    def test_asm_label_skips_a_prototype_without_a_body(self):
        self.assertEqual(resolve_entry(ENTRIES, "dotted.part.0"), ("c", "dotted_part_0_impl"))
        selected, _ = body_mutants(ENTRIES, "dotted.part.0")
        self.assertTrue(any("return reg & 4;" in text for _, text in selected))

    def test_file_scope_asm_stub_mutates_its_c_target(self):
        self.assertEqual(resolve_entry(ENTRIES, "stub")[0], "asm")
        selected, note = body_mutants(ENTRIES, "stub")
        self.assertIsNone(note)
        self.assertTrue(selected)
        self.assertTrue(all(label.startswith("stub_impl:") for label, _ in selected))
        self.assertTrue(any("return a0 - 1;" in text for _, text in selected))

    def test_file_scope_asm_stub_to_another_file_has_no_mutable_body(self):
        selected, note = body_mutants(ENTRIES, "outside")
        self.assertEqual(selected, [])
        self.assertIn("no mutable body: file-scope asm entry stub to extern_helper", note)

    def test_undefined_body_is_unsweepable_not_a_crash(self):
        with self.assertRaises(Unsweepable) as raised:
            select(ENTRIES, "missing.isra.0", semantic_only=False)
        self.assertIn("missing.isra.0, missing, missing_isra_0", str(raised.exception))
        with self.assertRaises(ValueError):
            body_span(ENTRIES, "missing")

    def test_unsweepable_writes_a_report_and_exits_3(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(mutation_sweep, "S", Path(tmp)), \
                mock.patch.dict(os.environ, {"C3_STRICT_LOGS": "1"}), \
                mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
            with self.assertRaises(SystemExit) as raised:
                mutation_sweep.unsweepable("x.isra.0", "no host verifier")
            report = json.loads((Path(tmp) / "sweep-x.isra.0-strict.json").read_text())
        self.assertEqual(raised.exception.code, mutation_sweep.UNSWEEPABLE)
        self.assertEqual((report["mutants"], report["unsweepable"], report["mode"]),
                         (0, "no host verifier", "strict"))

    def _fallback(self):
        """run_parallel on a body whose unmutated copy the verifier rejects."""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "body.c"
            src.write_text("int body(int x)\n{\n    return x == 3;\n}\n")
            ledger = json.dumps({"entries": {"body": {}}})
            job = {"verifier": "ble-mesh", "target": "body", "source": str(src),
                   "argv": lambda name, source, receipt: ["tools/fake_verify.py"]}
            real_read = Path.read_text
            with mock.patch.object(mutation_sweep, "S", Path(tmp)), \
                    mock.patch.object(mutation_sweep, "W", Path(tmp)), \
                    mock.patch.object(Path, "read_text", lambda self, *a, **k: ledger
                                      if self.name in ("replacements.json", "esp32c3.json") else real_read(self, *a, **k)), \
                    mock.patch.object(mutation_sweep, "_ledger_job", return_value=job), \
                    mock.patch.object(mutation_sweep, "job_fingerprint", return_value={}), \
                    mock.patch.object(mutation_sweep, "_grade_copy", return_value="behavior_failure"), \
                    mock.patch.object(mutation_sweep, "run", return_value="serial") as serial, \
                    mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
                return mutation_sweep.run_parallel("body", 1), serial.call_args

    def test_rejected_copy_falls_back_to_the_serial_sweep(self):
        result, call = self._fallback()
        self.assertEqual(result, "serial")
        self.assertEqual(call.args[0], "body")

    def _serial(self, baseline):
        """run() (the fallback and the --serial path) on a one-mutant-site body."""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "body.c"
            text = "int body(int x)\n{\n    return x == 3;\n}\n"
            src.write_text(text)
            graded = []
            with mock.patch.object(mutation_sweep, "S", Path(tmp)), \
                    mock.patch.object(mutation_sweep, "regress_outcome", return_value=baseline), \
                    mock.patch.object(mutation_sweep.subprocess, "run",
                                      lambda *a, **k: graded.append(a) or mock.Mock(returncode=1)), \
                    mock.patch.dict(os.environ, {"C3_STRICT_LOGS": "1"}), \
                    mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", io.StringIO()):
                try:
                    mutation_sweep.run("body", path=src)
                    code = 0
                except SystemExit as exit_:
                    code = exit_.code
                report = json.loads((Path(tmp) / "sweep-body-strict.json").read_text())
                unchanged = src.read_text() == text
            return code, report, graded, unchanged

    def test_serial_sweep_of_a_failing_baseline_is_unsweepable_not_all_killed(self):
        code, report, graded, unchanged = self._serial("behavior_failure")
        self.assertEqual(code, mutation_sweep.UNSWEEPABLE)
        self.assertEqual((report["mutants"], report["killed"]), (0, 0))
        self.assertIn("unmutated source not accepted", report["unsweepable"])
        self.assertEqual(graded, [])  # no mutant was graded
        self.assertTrue(unchanged)

    def test_serial_sweep_of_an_accepted_baseline_grades_its_mutants(self):
        code, report, graded, unchanged = self._serial("accepted")
        self.assertEqual(code, 0)
        self.assertNotIn("unsweepable", report)
        self.assertGreater(report["mutants"], 0)
        self.assertEqual(len(graded), report["mutants"])
        self.assertTrue(unchanged)

class NoMutantsTest(unittest.TestCase):
    def test_octal_and_zero_padded_literals_are_mutated(self):
        source = 'int f(void)\n{\n    return cmp(c, "01", 2) == 0 || cmp(c, "09", 2);\n}\n'
        generated = [text for _, text in mutants(source, "f")]
        self.assertTrue(any('"02"' in text for text in generated))
        self.assertTrue(any('"00"' in text for text in generated))
        self.assertTrue(any('"10"' in text for text in generated))
        self.assertTrue(any('"08"' in text for text in generated))

    def test_branch_on_a_truth_value_is_negated(self):
        (label, text), = mutants(ENTRIES, "hook")
        self.assertEqual(label, "negate-if@5")
        self.assertIn("if (!(cb)) cb();", text)
        self.assertIsNone(body_mutants(ENTRIES, "hook")[1])

    def test_condition_negation_applies_beside_token_mutants(self):
        labels = [label for label, _ in mutants(ENTRIES, "clone_body")]
        self.assertIn("'=='->'!='@11", labels)
        self.assertIn("negate-if@5", labels)


NEGATE = r"""
int loops(int n, const char *s)
{
#if (CONFIG_X)
    n++;
#elif defined(Y) && \
      (Z)
    n--;
#endif
    /* if (comment) */
    const char *lit = "while (x)";
    int size = sizeof(struct { int a[(n ? 1 : 2)]; }) + (int)sizeof (n > 0 ? n : 1);
    for (;;)
        break;
    for (int i = 0; i < n ; i++)
        s++;
    do {
        n--;
    } while (n > 3);
    while(*s)
        s++;
    if (n)
        return 1;
    else if ( (n & 2) )
        return 2;
    return size;
}
"""


class NegateConditionTest(unittest.TestCase):
    def test_each_condition_is_negated_once(self):
        generated = dict(negated_conditions(NEGATE[NEGATE.index("{") + 1:]))
        self.assertEqual(sorted({label.split("@")[0] for label in generated}),
                         ["negate-for", "negate-if", "negate-while"])
        texts = list(generated.values())
        self.assertEqual(len(texts), 5)
        self.assertTrue(any("for (int i = 0; !(i < n) ; i++)" in t for t in texts))
        self.assertTrue(any("} while (!(n > 3));" in t for t in texts))
        self.assertTrue(any("while(!(*s))" in t for t in texts))
        self.assertTrue(any("if (!(n))\n        return 1;" in t for t in texts))
        self.assertTrue(any("else if ( !((n & 2)) )" in t for t in texts))

    def test_preprocessor_comments_literals_and_sizeof_are_skipped(self):
        for _, text in negated_conditions(NEGATE[NEGATE.index("{") + 1:]):
            self.assertIn("#if (CONFIG_X)", text)
            self.assertIn("(Z)", text)
            self.assertIn("/* if (comment) */", text)
            self.assertIn('"while (x)"', text)
            self.assertIn("sizeof (n > 0 ? n : 1)", text)
            self.assertIn("for (;;)", text)

    def test_labels_are_keyword_offsets_in_the_body(self):
        body = NEGATE[NEGATE.index("{") + 1:]
        for label, _ in negated_conditions(body):
            keyword, offset = label[len("negate-"):].split("@")
            self.assertTrue(body.startswith(keyword, int(offset)), label)

    def test_negation_is_part_of_every_token_sweep(self):
        labels = [label for label, _ in mutants(NEGATE, "loops")]
        self.assertEqual(sum(label.startswith("negate-") for label in labels), 5)

    def test_no_mutant_notes_say_why(self):
        self.assertIn("straight-line code", body_mutants(ENTRIES, "calls_only")[1])
        self.assertIn("the body is empty", body_mutants(ENTRIES, "nothing")[1])
        self.assertIn("with no jump or call", body_mutants(TRAMPOLINE, "empty")[1])


class SemanticMutationTest(unittest.TestCase):
    def test_file_scoped_entry_edits_outside_the_body(self):
        entry = [("widen helper", [("unsigned helper_from_a0(unsigned code)\n{",
                                    "unsigned helper_from_a0(unsigned long code)\n{"),
                                   ("tail helper_from_a0", "tail helper_from_a0 ")])]
        with mock.patch.dict(SEMANTIC_MUTATIONS, {"tramp": entry}):
            (label, text), = semantic_mutants(TRAMPOLINE, "tramp")
        self.assertEqual(label, "widen helper")
        self.assertIn("helper_from_a0(unsigned long code)\n{", text)

    def test_file_scoped_entry_must_match_exactly_once(self):
        entry = [("ambiguous", [("helper_from_a0", "x")])]
        with mock.patch.dict(SEMANTIC_MUTATIONS, {"tramp": entry}):
            with self.assertRaises(ValueError):
                list(semantic_mutants(TRAMPOLINE, "tramp"))

    def test_every_semantic_mutation_applies_to_the_current_source(self):
        for name, entries in SEMANTIC_MUTATIONS.items():
            with self.subTest(name=name):
                text = (HELPERS / f"{name}.c").read_text()
                generated = list(semantic_mutants(text, name))
                self.assertEqual(len(generated), len(entries))
                self.assertEqual(len({label for label, _ in generated}), len(entries))
                self.assertTrue(all(mutated != text for _, mutated in generated))


class GradingTest(unittest.TestCase):
    def test_infrastructure_outcomes_are_not_killed(self):
        survivors, killed, broken, other = tally([
            ("a", "accepted"), ("b", "behavior_failure"), ("c", "compile_failure"),
            ("d", "no-receipt"), ("e", "exit-1")])
        self.assertEqual((survivors, killed, broken), (["a"], 1, 1))
        self.assertEqual(other, [("d", "no-receipt"), ("e", "exit-1")])

    def _graded_env(self, strict, inherited):
        seen = {}

        def fake_run(argv, **kwargs):
            seen.update(kwargs["env"])
            return mock.Mock(returncode=0)

        with mock.patch.dict(os.environ, inherited, clear=False), \
                mock.patch.object(mutation_sweep.subprocess, "run", fake_run):
            if "C3_STRICT_LOGS" not in inherited:
                os.environ.pop("C3_STRICT_LOGS", None)
            grade_direct("t", HELPERS / "zz_mut_test_none.c", strict)
        return seen.get("C3_STRICT_LOGS")

    def test_direct_grading_mode_is_exactly_the_strict_argument(self):
        self.assertEqual(self._graded_env(True, {}), "1")
        self.assertIsNone(self._graded_env(False, {}))
        self.assertIsNone(self._graded_env(False, {"C3_STRICT_LOGS": "1"}))
        self.assertEqual(self._graded_env(True, {"C3_STRICT_LOGS": "0"}), "1")


class Rv32ViewTest(unittest.TestCase):
    """Mutants come from the code RV32 compiles; other targets' branches are dropped."""
    C3 = "int f(int a)\n{\n    if (a == 1)\n        return 2;\n    return a + 3;\n}\n"
    GUARDED = ("int f(int a)\n{\n#ifndef __riscv\n    if (a != 7 && a > 9)\n        return 4;\n"
               "#else /* __riscv */\n    if (a == 1)\n        return 2;\n#endif /* __riscv */\n"
               "    return a + 3;\n}\n")
    SPLIT = ("#ifndef __riscv\nint f(int a, int b)\n#else /* __riscv */\nint f(int a)\n#endif /* __riscv */\n"
             "{\n    if (a == 1)\n        return 2;\n    return a + 3;\n}\n")

    def test_plain_text_is_its_own_view(self):
        view, runs = mutation_sweep.rv32_view(self.C3)
        self.assertIs(view, self.C3)
        self.assertEqual(runs, [(0, 0, len(self.C3))])

    def test_guarded_labels_match_the_c3_file(self):
        for text in (self.GUARDED, self.SPLIT):
            self.assertEqual(mutation_sweep.rv32_view(text)[0], self.C3)
            want = [label for label, _ in mutants(self.C3, "f")]
            got = list(mutants(text, "f"))
            self.assertEqual([label for label, _ in got], want)
            self.assertEqual([label for label, _ in select(text, "f", False)[0]], want)
            for (_, real), (_, c3) in zip(got, mutants(self.C3, "f")):
                # the dead branch survives untouched; the live code carries the mutation
                self.assertEqual(mutation_sweep.rv32_view(real)[0], c3)
                self.assertEqual(real.count("#ifndef __riscv"), 1)

    def test_undecidable_and_other_groups_are_kept(self):
        text = ("#if defined(__riscv) && CONFIG_X\nint g;\n#endif\n#ifdef CONFIG_Y\nint h;\n#endif\n"
                "#if !defined(__XTENSA__)\nint k;\n#else\nint x;\n#endif\n")
        self.assertEqual(mutation_sweep.rv32_view(text)[0],
                         "#if defined(__riscv) && CONFIG_X\nint g;\n#endif\n#ifdef CONFIG_Y\nint h;\n#endif\nint k;\n")


_needs.apply(globals())


if __name__ == "__main__":
    unittest.main()
