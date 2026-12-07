# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The image-wide flag walk finds every read of a flag left live, and says when there is none."""
from collections import defaultdict, namedtuple
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oracle.armv8m.thumb_flags import closure, continuations, flag_use, unobserved_after_return, walk  # noqa: E402
from oracle.armv8m.thumb_flow import Effect, NZCV, parse_listing  # noqa: E402

sys.path.remove(str(ROOT))

Function = namedtuple("Function", "pc size names")
Inbound = namedtuple("Inbound", "pc kind")


class Image:
    """The part of a linked image the walk uses, built from an objdump-style listing."""

    def __init__(self, listing, functions, *, taken=(), writes=(), unsized=None):
        self.instructions = parse_listing(listing)
        self.functions = {pc: Function(pc, size, (name,)) for name, (pc, size) in functions.items()}
        self.symbols = {name: {pc} for name, pc in (unsized or {}).items()}
        self.roots = set()
        self.taken = set(taken)
        self.flag_writers = set(writes)
        self.inbound = defaultdict(list)
        for instruction in self.instructions.values():
            if instruction.target is not None:
                self.inbound[instruction.target].append(Inbound(instruction.pc, instruction.op))

    def _address_taken(self, pc):
        return pc in self.taken

    def alternate_entries(self, function):
        return ()

    def table_branches(self, function):
        return {}

    def summary(self, target):
        return Effect(frozenset(), NZCV if target in self.flag_writers else frozenset())


# leaf (0x00): returns without touching the flags.
# setter (0x10): writes the flags, then returns.
# caller (0x20): calls leaf, then reads C.
# quiet (0x30): calls leaf, then compares before it branches.
# early (0x40): reads Z as its first instruction.
# pointer (0x50): calls through r3, then reads N.
# wrapper (0x60): tail-jumps to leaf; outer (0x70) calls wrapper, then reads V.
LISTING = (
    "   0: 4770\tbx lr\n"
    "  10: 2800\tcmp r0, #0\n"
    "  12: 4770\tbx lr\n"
    "  20: f7ff ffee\tbl 0 <leaf>\n"
    "  24: d200\tbcs.n 28 <caller+0x8>\n"
    "  26: 2001\tmovs r0, #1\n"
    "  28: 4770\tbx lr\n"
    "  30: f7ff ffe6\tbl 0 <leaf>\n"
    "  34: 2800\tcmp r0, #0\n"
    "  36: d000\tbeq.n 3a <quiet+0xa>\n"
    "  38: 2001\tmovs r0, #1\n"
    "  3a: 4770\tbx lr\n"
    "  40: bf08\tit eq\n"
    "  42: 2001\tmoveq r0, #1\n"
    "  44: 4770\tbx lr\n"
    "  50: 4798\tblx r3\n"
    "  52: d400\tbmi.n 56 <pointer+0x6>\n"
    "  54: 2001\tmovs r0, #1\n"
    "  56: 4770\tbx lr\n"
    "  60: f7ff bfce\tb.w 0 <leaf>\n"
    "  70: f7ff fff6\tbl 60 <wrapper>\n"
    "  74: d600\tbvs.n 78 <outer+0x8>\n"
    "  76: 2001\tmovs r0, #1\n"
    "  78: 4770\tbx lr\n"
)
ALL = {"leaf": (0x00, 2), "setter": (0x10, 4), "caller": (0x20, 10), "quiet": (0x30, 12), "early": (0x40, 6),
       "pointer": (0x50, 8), "wrapper": (0x60, 4), "outer": (0x70, 10)}


def image(*names, **options):
    """An image of only the named functions; calls to the others leave the image."""
    keep = {name: ALL[name] for name in names}
    lines = [line for line in LISTING.splitlines(keepends=True)
             if any(start <= int(line.split(":")[0], 16) < start + size for start, size in keep.values())]
    return Image("".join(lines), keep, **options)


class FlagUse(unittest.TestCase):
    def use(self, text):
        return flag_use(next(iter(parse_listing(f"   0: 0000\t{text}\n").values())))

    def test_reads_and_writes(self):
        self.assertEqual(self.use("cmp r0, #1"), (frozenset(), NZCV))
        self.assertEqual(self.use("adds r0, #1"), (frozenset(), NZCV))
        self.assertEqual(self.use("add.w r0, r0, #1"), (frozenset(), frozenset()))
        self.assertEqual(self.use("adc.w r0, r0, #1"), (frozenset("C"), frozenset()))
        self.assertEqual(self.use("lsls r1, r7, #31"), (frozenset(), frozenset("NZC")))
        self.assertEqual(self.use("it hi"), (frozenset("CZ"), frozenset()))
        self.assertEqual(self.use("bne.n 10 <x>"), (frozenset("Z"), frozenset()))
        self.assertEqual(self.use("mrs r0, apsr"), (NZCV, frozenset()))
        self.assertEqual(self.use("mrs r2, psp"), (frozenset(), frozenset()))
        self.assertEqual(self.use("mrs r0, primask"), (frozenset(), frozenset()))
        self.assertEqual(self.use("vselge.f32 s0, s1, s2"), (frozenset("NV"), frozenset()))

    def test_an_unmodeled_instruction_keeps_the_flags_live(self):
        self.assertEqual(self.use("vadd.f32 s0, s1, s2"), (frozenset(), frozenset()))

    def test_a_predicated_write_is_not_a_definite_write(self):
        listing = parse_listing("   0: bf08\tit eq\n   2: 2800\tcmpeq r0, #0\n")
        self.assertEqual(flag_use(listing[2]), (frozenset("Z"), frozenset()))


class FlagWalk(unittest.TestCase):
    def test_a_write_before_any_read_ends_the_path(self):
        found = walk(image("leaf", "quiet"), [0x34])
        self.assertTrue(found.clean)

    def test_a_read_is_found_on_either_arm(self):
        found = walk(image("leaf", "caller"), [0x24])
        self.assertEqual(found.reads, {0x24: frozenset("C")})

    def test_a_return_continues_at_every_direct_caller(self):
        both = image("leaf", "caller", "quiet")
        direct, pointer = continuations(both, both.functions[0x00])
        self.assertEqual((direct, pointer), ({0x24, 0x34}, False))
        self.assertEqual(walk(both, [0x00]).reads, {0x24: frozenset("C")})
        self.assertFalse(unobserved_after_return(image("leaf", "caller"), Function(0x00, 2, ("leaf",))))

    def test_a_tail_jump_hands_its_return_to_the_jumper(self):
        chained = image("leaf", "wrapper", "outer")
        direct, pointer = continuations(chained, chained.functions[0x00])
        self.assertEqual((direct, pointer), ({0x74}, False))
        self.assertEqual(walk(chained, [0x00]).reads, {0x74: frozenset("V")})

    def test_a_call_passes_on_what_the_callee_does_not_write(self):
        self.assertEqual(walk(image("leaf", "caller"), [0x20]).reads, {0x24: frozenset("C")})
        self.assertTrue(walk(image("leaf", "caller", writes=(0x00,)), [0x20]).clean)

    def test_a_return_without_callers_is_a_pointer_return(self):
        alone = image("leaf")
        self.assertEqual(continuations(alone, alone.functions[0x00]), (set(), True))
        self.assertEqual(continuations(image("leaf", "quiet", taken=(0x00,)), Function(0x00, 2, ("leaf",))),
                         ({0x34}, True))

    def test_leaving_the_listed_code_is_an_escape(self):
        # Every flag is written before the listing ends: nothing escapes.
        self.assertEqual(walk(Image("   0: 2800\tcmp r0, #0\n", {"f": (0, 4)}), [0]).escapes, set())
        # `movs` leaves C and V live, and so does `nop`; then the listing ends.
        for text in ("2001\tmovs r0, #1", "46c0\tnop"):
            found = walk(Image(f"   0: {text}\n", {"f": (0, 4)}), [0])
            self.assertEqual(found.escapes, {("not an instruction", 2)})
            self.assertFalse(found.clean)


class Closure(unittest.TestCase):
    def test_clean_image_holds_and_frees_the_return_flags(self):
        clean = image("leaf", "setter", "quiet")
        self.assertTrue(closure(clean)["holds"])
        self.assertTrue(unobserved_after_return(clean, clean.functions[0x00]))

    def test_a_function_that_reads_its_entry_flags_breaks_it(self):
        dirty = image("leaf", "quiet", "early")
        result = closure(dirty)
        self.assertFalse(result["holds"])
        # A flag is reported at its first reader on a path, here the IT instruction.
        self.assertEqual(result["entry_reads"], {0x40: frozenset("Z")})
        self.assertFalse(unobserved_after_return(dirty, dirty.functions[0x00]))

    def test_a_read_after_an_indirect_call_breaks_it(self):
        dirty = image("leaf", "quiet", "pointer")
        result = closure(dirty)
        self.assertFalse(result["holds"])
        self.assertEqual(result["call_reads"], {0x52: frozenset("N")})
        self.assertEqual(result["indirect_calls"], 1)

    def test_a_function_without_a_size_is_checked_as_well(self):
        # `early` reads Z first.  Known only as a call target or as an unsized symbol, it still breaks the fact.
        listing = ("  30: f000 f806\tbl 40 <early>\n  34: 2800\tcmp r0, #0\n  36: 4770\tbx lr\n"
                   "  40: bf08\tit eq\n  42: 2001\tmoveq r0, #1\n  44: 4770\tbx lr\n")
        called = Image(listing, {"quiet": (0x30, 8)})
        self.assertEqual(closure(called)["entry_reads"], {0x40: frozenset("Z")})
        self.assertEqual((closure(called)["entries"], closure(called)["unsized_entries"]), (2, 1))
        lone = Image(listing.split("  40:")[0] + "  40:" + listing.split("  40:")[1], {"quiet": (0x30, 8)},
                     unsized={"early": 0x40})
        self.assertFalse(closure(lone)["holds"])
        # An unsized symbol inside a sized function does not split it.
        inner = Image(listing, {"quiet": (0x30, 8)}, unsized={"label": 0x34})
        self.assertEqual(closure(inner)["entries"], 2)

    def test_a_caller_that_reads_after_the_call_is_an_entry_read_too(self):
        # `caller` may be reading its own incoming C, passed through a callee that writes no flag.
        self.assertEqual(closure(image("leaf", "caller"))["entry_reads"], {0x24: frozenset("C")})
        self.assertTrue(closure(image("leaf", "caller", writes=(0x00,)))["holds"])


if __name__ == "__main__":
    unittest.main()
