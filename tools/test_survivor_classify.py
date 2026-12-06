# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand-made mutants for survivor_classify.py: one or more per class, and negative
controls (mutants that change behaviour) that must land in unknown."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import syspath_guard  # noqa: E402

# survivor_classify puts tools/ and rv32-capacity on sys.path when imported.
with syspath_guard.rv32_capacity():
    import survivor_classify as sc

# rv32-capacity stays on sys.path only while this module's own tests run (syspath_guard.py).
setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

try:
    sc.tool("gcc")
    HAVE_GCC = True
except RuntimeError:
    HAVE_GCC = False

SOURCE = r'''
#include <stdint.h>
extern void wifi_log(int level, uint32_t tag, const char *fmt, ...);
extern void wifi_assert(int cond, const char *file, const char *func, uint32_t line);
extern void __assert_func(const char *file, int line, const char *func, const char *expr);
extern int consume(int);
extern int g_a, g_b, g_out;

int shift(int a) { return a << 1; }

int global_read(void) { return g_a; }

int log_level(int a)
{
    if (a > 3)
        wifi_log(1, 0x400, "a=%d\n", a + 5);
    return consume(a);
}

int log_value_reused(int a)
{
    int v = a + 5;
    wifi_log(1, 0x400, "v=%d\n", v);
    return v;
}

void log_string(int a)
{
    wifi_log(1, 0x400, "rx 12 frames %d\n", a);
}

int string_returned(int a)
{
    return (int)(intptr_t)"ab1";
}

void assert_line(int a)
{
    wifi_assert(a != 7, "x.c", "assert_line", 120u);
    g_out = a;
}

void assert_cond(int a)
{
    wifi_assert(a != 7, "x.c", "assert_cond", 130u);
    g_out = a;
}

void hang_block(int a)
{
    if (a == 0) {
        wifi_log(0, 0x400, "fatal %d\n", a + 40);
        for (;;) {}
    }
    g_out = a;
}

int abort_line(int a)
{
    if (a < 0)
        __assert_func("x.c", 77, "abort_line", "a >= 0");
    return a;
}

int asm_dead(int a)
{
    __asm__ volatile ("addi t0, %0, 1" :: "r"(a) : "t0");
    return a;
}

int asm_live(int a)
{
    int r;
    __asm__ volatile ("addi %0, %1, 1" : "=r"(r) : "r"(a));
    return r;
}

int asm_branch(int a)
{
    int r;
    __asm__ volatile ("addi %0, %1, 1" : "=r"(r) : "r"(a));
    if (r == 3)
        return consume(1);
    return 0;
}

int asm_log_then_branch(int a)
{
    int r;
    __asm__ volatile ("addi %0, %1, 1" : "=r"(r) : "r"(a));
    wifi_log(1, 0x400, "r=%d\n", r);
    if (r == 3)
        g_out = 1;
    return 0;
}

void global_void_a0(int a)
{
    g_out = a;
    __asm__ volatile ("li a0, 0" ::: "a0");
}

static void __attribute__((noinline)) local_void_a0(int a)
{
    g_out = a;
    __asm__ volatile ("li a0, 0" ::: "a0");
}

void call_local_void(int a) { local_void_a0(a); g_out = 3; }

static void __attribute__((noinline)) callback_void_a0(int a)
{
    g_out = a + 1;  /* distinct from local_void_a0, which -fipa-icf would otherwise fold */
    __asm__ volatile ("li a0, 0" ::: "a0");
}

extern void register_cb(void (*cb)(int));
void register_callback(void) { register_cb(callback_void_a0); }

int stack_dead(int a)
{
    volatile int slot;
    slot = a + 1;
    slot = 9;
    return a;
}

int stack_read(int a)
{
    volatile int slot;
    slot = a + 1;
    return slot;
}

__asm__(".pushsection .rodata.extra.str1.1,\"aMS\",@progbits,1\n"
        ".Lextra: .asciz \"abc\"\n"
        ".popsection\n");

int compare(int a) { return a < 5 ? consume(1) : consume(2); }

void store_value(int a) { g_out = a + 2; }

struct pair { int x, y; };

void log_field(const struct pair *p)
{
    wifi_log(1, 0x400, "x=%d\n", p->x);
}

int table(int a)
{
    switch (a) {
    case 0: return consume(10);
    case 1: return consume(11);
    case 2: return consume(12);
    case 3: return consume(13);
    case 4: return consume(14);
    case 5: return consume(15);
    default: return 0;
    }
}

extern void **g_funcs;
typedef int (*post_fn)(int, int, int, int);

int indirect_tail(int a)
{
    post_fn f = (post_fn)g_funcs[65];
    return f(13, a, 0, 1);
}

int loop_bound(int *p, int n)
{
    int s = 0;
    for (int i = 0; i < n; i++)
        s += p[i];
    return s;
}
'''


def mutate(old, new):
    assert SOURCE.count(old) == 1, old
    return SOURCE.replace(old, new)


@unittest.skipUnless(HAVE_GCC, "needs the ESP-IDF RISC-V toolchain")
class ClassifyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.work = Path(cls.tmp.name)
        cls.variants = [("verifier", [sc.tool("gcc"), *sc.BASE_CC])]
        cls.originals = sc.compile_originals(SOURCE, cls.work, cls.variants, cls.work / "orig")
        cls.count = 0

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def classify(self, old, new):
        type(self).count += 1
        return sc.classify_mutant(self.originals, mutate(old, new), self.work, self.work / f"m{self.count}")

    def classify_in(self, header, old, new):
        """Mutate the first OLD after HEADER (a function's first line)."""
        start = SOURCE.index(header)
        k = SOURCE.index(old, start)
        type(self).count += 1
        mutated = SOURCE[:k] + new + SOURCE[k + len(old):]
        return sc.classify_mutant(self.originals, mutated, self.work, self.work / f"m{self.count}")

    def assertClass(self, expected, old, new):
        cls, reason = self.classify(old, new)
        self.assertEqual(cls, expected, f"{old!r} -> {new!r}: {reason}")

    # class 1: identical object code
    def test_equivalent_same_code(self):
        self.assertClass("equivalent", "return a << 1;", "return a * 2;")

    def test_equivalent_comment_only(self):
        self.assertClass("equivalent", "int compare(int a)", "/* 1 */ int compare(int a)")

    def test_section_entry_size_is_not_equivalent(self):
        # Same bytes, but the linker merges an entsize-2 string section differently.
        cls, reason = self.classify('"aMS\\",@progbits,1', '"aMS\\",@progbits,2')
        self.assertEqual(cls, "unknown")
        self.assertIn("section header", reason)

    def test_relocation_only_change_is_not_equivalent(self):
        # Same instruction bytes (relocations hold the address), different global.
        self.assertClass("unknown", "{ return g_a; }", "{ return g_b; }")

    # class 2: assert or log only
    def test_log_argument(self):
        self.assertClass("assert_log", '"a=%d\\n", a + 5);', '"a=%d\\n", a + 6);')

    def test_log_level(self):
        self.assertClass("assert_log", 'wifi_log(1, 0x400, "a=%d', 'wifi_log(2, 0x400, "a=%d')

    def test_log_string_literal(self):
        self.assertClass("assert_log", '"rx 12 frames', '"rx 13 frames')

    def test_assert_line(self):
        self.assertClass("assert_log", '"assert_line", 120u', '"assert_line", 121u')

    def test_hang_block(self):
        self.assertClass("assert_log", "a + 40);", "a + 41);")

    def test_abort_argument(self):
        self.assertClass("assert_log", '"x.c", 77,', '"x.c", 78,')

    # class 3: dead store or dead register
    def test_dead_register(self):
        self.assertClass("dead", '"addi t0, %0, 1"', '"addi t0, %0, 2"')

    def test_dead_a0_in_static_void(self):
        cls, reason = self.classify_in("static void __attribute__((noinline)) local_void_a0", '"li a0, 0"', '"li a0, 1"')
        self.assertEqual(cls, "dead", reason)

    def test_dead_stack_store(self):
        self.assertClass("dead", "slot = a + 1;\n    slot = 9;", "slot = a + 2;\n    slot = 9;")

    # negative controls: behaviour changes, must be unknown
    def test_log_value_also_returned(self):
        self.assertClass("unknown", "int v = a + 5;", "int v = a + 6;")

    def test_log_guard(self):
        self.assertClass("unknown", "if (a > 3)", "if (a >= 3)")

    def test_assert_condition(self):
        self.assertClass("unknown", "wifi_assert(a != 7, \"x.c\", \"assert_cond\"",
                         "wifi_assert(a != 8, \"x.c\", \"assert_cond\"")

    def test_hang_guard(self):
        self.assertClass("unknown", "if (a == 0) {", "if (a == 1) {")

    def test_returned_string(self):
        self.assertClass("unknown", '"ab1"', '"ab2"')

    def test_live_register(self):
        cls, reason = self.classify_in("int asm_live(int a)", '"addi %0, %1, 1"', '"addi %0, %1, 2"')
        self.assertEqual(cls, "unknown", reason)

    def test_changed_value_decides_branch(self):
        cls, reason = self.classify_in("int asm_branch(int a)", '"addi %0, %1, 1"', '"addi %0, %1, 2"')
        self.assertEqual(cls, "unknown")
        self.assertIn("branch", reason)

    def test_log_argument_also_tested(self):
        cls, reason = self.classify_in("int asm_log_then_branch(int a)", '"addi %0, %1, 1"', '"addi %0, %1, 2"')
        self.assertEqual(cls, "unknown", reason)

    def test_a0_of_global_void_function(self):
        # Retail callers may read a0 of a body whose C prototype says void.
        cls, reason = self.classify_in("void global_void_a0(int a)", '"li a0, 0"', '"li a0, 1"')
        self.assertEqual(cls, "unknown")
        self.assertIn("a0 at return", reason)

    def test_a0_of_static_callback(self):
        # A static function whose address escapes may be called (and its a0 read) by retail.
        cls, reason = self.classify_in("static void __attribute__((noinline)) callback_void_a0",
                                       '"li a0, 0"', '"li a0, 1"')
        self.assertEqual(cls, "unknown", reason)

    def test_stack_store_read_back(self):
        self.assertClass("unknown", "slot = a + 1;\n    return slot;", "slot = a + 2;\n    return slot;")

    def test_comparison(self):
        self.assertClass("unknown", "a < 5 ?", "a <= 5 ?")

    def test_stored_value(self):
        self.assertClass("unknown", "g_out = a + 2;", "g_out = a + 3;")

    def test_call_argument(self):
        self.assertClass("unknown", "consume(1) :", "consume(0) :")

    def test_indirect_tail_call_argument(self):
        # `c.jr a5` through a function-pointer table leaves the function with a3 live: a call
        self.assertClass("unknown", "f(13, a, 0, 1);", "f(13, a, 0, 2);")

    def test_loop_bound(self):
        self.assertClass("unknown", "i < n;", "i <= n;")

    def test_jump_table_case(self):
        self.assertClass("unknown", "case 3: return consume(13);", "case 6: return consume(13);")

    def test_jump_table_body(self):
        self.assertClass("unknown", "case 4: return consume(14);", "case 4: return consume(15);")

    def test_changed_load_is_not_proven(self):
        # Log-only in fact, but a load from a changed address could fault: not proven.
        cls, reason = self.classify("p->x);", "p->y);")
        self.assertEqual(cls, "unknown")
        self.assertIn("lw", reason)

    def test_uncompilable_mutant(self):
        cls, reason = self.classify("return a << 1;", "return a <<< 1;")
        self.assertEqual(cls, "unknown")
        self.assertIn("does not compile", reason)


class SiteTest(unittest.TestCase):
    def test_site_is_first_changed_line(self):
        line, code = sc.site("a\nint b = 1;\n", "a\nint b = 2;\n")
        self.assertEqual((line, code), (2, "int b = 1;"))


class ShardTest(unittest.TestCase):
    def test_shards_partition_and_balance(self):
        reports = [(Path(f"sweep-f{i}-strict.json"), {"survivors": ["x"] * n})
                   for i, n in enumerate([9, 1, 5, 4, 3, 3, 2, 1])]
        shards = [sc.shard(reports, i, 3) for i in range(3)]
        names = sorted(str(q) for part in shards for q, _ in part)
        self.assertEqual(names, sorted(str(q) for q, _ in reports))  # every report exactly once
        loads = [sum(len(r["survivors"]) for _, r in part) for part in shards]
        self.assertEqual(sorted(loads), [9, 9, 10])


if __name__ == "__main__":
    unittest.main()
