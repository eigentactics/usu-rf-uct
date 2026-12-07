# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The linked proposal checker derives each rule label from what it measured.

The label and lockstep tests are hermetic.  LinkedFirmware assembles a small
Arm M33 image with one substitution of each kind and runs the checker on
it with Unicorn; it needs the Arm GNU tools, pyelftools and Unicorn.
"""
from collections import Counter
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

import _needs

_needs.guard_module(__name__)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oracle.armv8m.linked_check import (Measurement, derive_rule, lockstep, observable_difference,  # noqa: E402
                                        scratch_difference, state_difference)

sys.path.remove(str(ROOT))


def state(pc, *, flags=0, **registers):
    values = [0] * 15
    for name, value in registers.items():
        values[("sp", "lr").index(name) + 13 if name in ("sp", "lr") else int(name[1:])] = value
    return (pc, *values, flags)


def measured(**fields):
    return Measurement(compared=8, reached=8, **fields)


class RuleFromMeasurement(unittest.TestCase):
    def test_no_difference_is_sameval_only_for_every_reaching_operand(self):
        same = measured(identical=8)
        self.assertEqual(derive_rule(same, exact=True)[0], "R-SAMEVAL")
        self.assertIsNone(derive_rule(same, exact=None)[0])
        rule, basis = derive_rule(same, exact=False)
        self.assertIsNone(rule)
        self.assertIn("stated bound", basis)
        self.assertEqual(derive_rule(same, exact=False, bound="count is 6..13")[0], "R-RANGE")
        # A bound does not turn an exact agreement into a range claim.
        self.assertEqual(derive_rule(same, exact=True, bound="count is 6..13")[0], "R-SAMEVAL")

    def test_walked_dead_differences_are_deadreg_or_flags(self):
        self.assertEqual(derive_rule(measured(differing={"r3"}), exact=True)[0], "R-DEADREG")
        self.assertEqual(derive_rule(measured(differing={"N", "C"}), exact=True)[0], "R-FLAGS")
        self.assertEqual(derive_rule(measured(differing={"r4", "Z"}), exact=True)[0], "R-DEADREG")

    def test_a_dead_difference_does_not_hide_a_range_dependence(self):
        # The dead register is all that differs on the cases, but the operand analysis found that
        # the rest agrees only for some operands: a range claim, whatever is dead.
        for names in ({"r2"}, {"N", "C"}, {"r2", "Z"}):
            with self.subTest(names=names):
                rule, basis = derive_rule(measured(differing=names), exact=False)
                self.assertIsNone(rule)
                self.assertIn("over a range of operands: R-RANGE needs a stated bound", basis)
                self.assertEqual(derive_rule(measured(differing=names), exact=False, bound="|r1| <= 128")[0],
                                 "R-RANGE")
                # Without the analysis there is no dead claim either.
                rule, basis = derive_rule(measured(differing=names))
                self.assertIsNone(rule)
                self.assertIn("operand analysis is missing", basis)
        read = measured(differing={"r5"}, live=Counter({(0x28, "r5"): 8}), consumers={(0x28, "r5"): "data"})
        self.assertIsNone(derive_rule(read, exact=False, masked=True)[0])

    def test_a_walked_live_difference_is_never_a_dead_claim(self):
        flags = measured(differing={"C", "Z"}, live=Counter({(0x86, "C"): 3}),
                         consumers={(0x86, "C"): "conditional"})
        rule, basis = derive_rule(flags)
        self.assertIsNone(rule)
        self.assertIn("R-RANGE needs a stated bound", basis)
        self.assertEqual(derive_rule(flags, bound="r2 is -1 or 0..3")[0], "R-RANGE")
        unread = measured(differing={"r1"}, live=Counter({("return", "r1"): 2}), unexercised={("return", "r1")})
        self.assertIsNone(derive_rule(unread)[0])
        self.assertIsNone(derive_rule(unread, masked=True)[0])

    def test_masked_register_readers_are_mod(self):
        read = measured(differing={"r5"}, live=Counter({(0x28, "r5"): 8}), consumers={(0x28, "r5"): "data"})
        self.assertEqual(derive_rule(read, masked=True)[0], "R-MOD")
        self.assertIsNone(derive_rule(read, masked=False)[0])
        self.assertIsNone(derive_rule(read)[0])
        call = measured(differing={"r5"}, live=Counter({(0x28, "r5"): 8}), consumers={(0x28, "r5"): "call"})
        self.assertIsNone(derive_rule(call, masked=True)[0])
        with_flags = measured(differing={"r5", "C"}, live=Counter({(0x28, "r5"): 8, (0x2a, "C"): 8}),
                              consumers={(0x28, "r5"): "data"}, unexercised={(0x2a, "C")})
        self.assertIsNone(derive_rule(with_flags, masked=True)[0])

    def test_what_only_one_run_does_before_the_join_can_demand_a_bound(self):
        dead = {"differing": {"lr", "C"}}
        for fields, text in (({"returns": {(0x92, 0x7e): 3}}, "returns into the body"),
                             ({"dependent": [{"decision": "mutant +0x80 #0"}]}, "only one run takes")):
            with self.subTest(fields=fields):
                rule, basis = derive_rule(measured(**dead, **fields))
                self.assertIsNone(rule)
                self.assertIn(text, basis)
                self.assertIn("stated bound", basis)
                self.assertEqual(derive_rule(measured(**dead, **fields), bound="slot 1 returns 0")[0], "R-RANGE")
                # Not even an agreement in every register is a same-value claim then.
                self.assertIsNone(derive_rule(measured(**fields), exact=True)[0])
        # Decisions that went both ways, or whose inputs change nothing, leave the label alone.
        self.assertEqual(derive_rule(measured(**dead, decisions={("mutant", 0x6c, 0): {0x38, 0x6e}}), exact=True)[0],
                         "R-DEADREG")

    def test_a_transfer_that_does_not_come_back_where_it_should_is_found(self):
        from oracle.armv8m.linked_check import strays
        from oracle.armv8m.thumb_flow import parse_listing

        listing = ("  10: 4798\tblx r3\n  12: 2800\tcmp r0, #0\n  14: bf08\tit eq\n  16: 4770\tbxeq lr\n"
                   "  18: 4718\tbx r3\n")
        body = SimpleNamespace(instructions=parse_listing(listing), start=0x10)

        def run(*pcs):
            return strays(body, None, None, [(pc,) for pc in pcs])

        # A call comes back to the next instruction; a return and a tail transfer do not come back.
        self.assertEqual(run(0x10, 0x12, 0x14, 0x16), [])
        self.assertEqual(run(0x10, 0x12, 0x14, 0x16, 0x18), [])          # `bxeq lr` not taken
        self.assertEqual(run(0x10), [])                                  # cut inside the callee
        self.assertEqual(run(0x10, 0x14), [(0, 4)])                      # the callee returned elsewhere
        self.assertEqual(run(0x18, 0x12, 0x14, 0x16), [(8, 2)])          # a tail transfer came back
        self.assertEqual(run(0x16, 0x12, 0x14, 0x16), [(6, 2)])          # so did a return
        # The mutant's form at the site decides what is expected there.
        tail = parse_listing("  10: 4718\tbx r3\n")[0x10]
        self.assertEqual(strays(body, 0x10, tail, [(0x10,), (0x12,)]), [(0, 2)])

    def test_a_divide_by_zero_in_one_run_withholds_the_label(self):
        from oracle.armv8m.linked_check import divides_by_zero
        from oracle.armv8m.thumb_flow import parse_listing

        divide = parse_listing("   0: fbb3 f3f0\tudiv r3, r3, r0\n")[0]
        self.assertTrue(divides_by_zero(divide, state(0, r3=7)))
        self.assertFalse(divides_by_zero(divide, state(0, r0=2, r3=7)))
        self.assertFalse(divides_by_zero(parse_listing("   0: 4403\tadd r3, r0\n")[0], state(0)))
        self.assertFalse(divides_by_zero(None, state(0)))
        rule, basis = derive_rule(measured(differing={"r3"}, zero_divides=Counter({("mutant", 0x78): 3})))
        self.assertIsNone(rule)
        self.assertIn("CCR.DIV_0_TRP", basis)
        self.assertEqual(derive_rule(measured(differing={"r3"}, zero_divides=Counter({("mutant", 0x78): 3})),
                                     bound="the trap is off")[0], "R-RANGE")

    def test_what_counts_as_a_decision(self):
        from oracle.armv8m.linked_check import decides_on
        from oracle.armv8m.thumb_flow import parse_listing

        def inputs(text):
            return sorted(decides_on(list(parse_listing(f"   0: 0000\t{text}\n").values())[-1]))

        self.assertEqual(inputs("bne.n 10 <x>"), ["Z"])
        self.assertEqual(inputs("it hi"), ["C", "Z"])
        self.assertEqual(inputs("cbnz r5, 10 <x>"), ["r5"])
        self.assertEqual(inputs("tbb [pc, r2]"), ["r2"])
        self.assertEqual(inputs("blx r3"), ["r3"])
        self.assertEqual(inputs("bx r12"), ["r12"])
        for text in ("b.n 10 <x>", "bl 10 <x>", "bx lr", "adds r0, #1", "pop {r4, pc}", "ldr r0, [r1, #0]"):
            self.assertEqual(inputs(text), [], text)

    def test_unusable_measurements_have_no_rule(self):
        for fields, text in (({"killed": 1}, "killed"), ({"off_boundary": True}, "not retail instructions"),
                             ({"callee_paths": 1}, "callee takes a different path")):
            with self.subTest(fields=fields):
                rule, basis = derive_rule(measured(differing={"r3"}, **fields), exact=True, masked=True)
                self.assertIsNone(rule)
                self.assertIn(text, basis)
        rule, basis = derive_rule(Measurement(compared=8), exact=True)
        self.assertIsNone(rule)
        self.assertIn("unreached", basis)
        # A killed position stays killed whatever bound is offered.
        self.assertIsNone(derive_rule(measured(killed=1), exact=True, bound="anything")[0])


class Lockstep(unittest.TestCase):
    def test_state_difference_names_registers_and_flags(self):
        self.assertEqual(state_difference(state(4, r3=1, flags=1 << 29), state(4, r3=2, lr=5)),
                         frozenset({"r3", "lr", "C"}))
        self.assertEqual(state_difference(state(4, r3=1), state(4, r3=1)), frozenset())

    def test_identical_and_differing_traces(self):
        retail = (state(0), state(2, r1=1), state(4, r1=1))
        self.assertFalse(lockstep(retail, retail).diverged)
        mutant = (state(0), state(2, r1=9), state(4, r1=1))
        step = lockstep(retail, mutant)
        self.assertFalse(step.diverged)
        self.assertEqual([names for _, _, names in step.prefix], [frozenset(), frozenset({"r1"}), frozenset()])

    def test_divergence_and_reconvergence(self):
        retail = (state(0), state(2), state(4), state(10), state(12))
        mutant = (state(0), state(2), state(6), state(8), state(10, r3=7), state(12))
        step = lockstep(retail, mutant)
        self.assertTrue(step.diverged)
        self.assertEqual((step.retail_only, step.mutant_only), ((4,), (6, 8)))
        self.assertEqual([(pc, names) for _, pc, names in step.suffix], [(10, frozenset({"r3"})), (12, frozenset())])
        shorter = lockstep(retail, retail[:3])
        self.assertTrue(shorter.diverged)
        self.assertEqual(shorter.retail_only, (10, 12))


def outcome(**fields):
    base = {"error": None, "registers": (0,) * 15, "apsr": 0, "masks": (0, 0, 0, 0), "ram": "a", "dead_stack": "b",
            "peripherals": "c", "traffic": (), "writes": (), "calls": (), "trace": (), "path": b"d",
            "order": b""}
    return SimpleNamespace(**{**base, **fields})


class ExitState(unittest.TestCase):
    def test_observable_and_scratch_split_follows_the_aapcs(self):
        changed = tuple(index + 1 for index in range(15))
        a, b = outcome(), outcome(registers=changed, apsr=1 << 29)
        self.assertEqual(observable_difference(a, b, 1), ["r0", *(f"r{i}" for i in range(4, 12)), "sp"])
        self.assertEqual(scratch_difference(a, b, 1), frozenset({"r1", "r2", "r3", "r12", "lr", "C"}))
        # With no result words r0 is scratch; with two, r1 is observable.
        self.assertNotIn("r0", observable_difference(a, b, 0))
        self.assertIn("r0", scratch_difference(a, b, 0))
        self.assertIn("r1", observable_difference(a, b, 2))

    def test_effects_and_completion_are_observable(self):
        a = outcome()
        self.assertEqual(observable_difference(a, outcome(ram="x"), 1), ["memory"])
        self.assertEqual(observable_difference(a, outcome(writes=((0x20000000, 1, 0),)), 1), ["memory traffic"])
        self.assertEqual(observable_difference(a, outcome(traffic=((0x40000000, 4),)), 1), ["peripheral traffic"])
        self.assertEqual(observable_difference(a, outcome(peripherals="x"), 1), ["peripheral state"])
        self.assertEqual(observable_difference(a, outcome(calls=((8, 1),)), 1), ["calls"])
        self.assertEqual(observable_difference(a, outcome(masks=(1, 0, 0, 0)), 1), ["PRIMASK"])
        self.assertEqual(observable_difference(a, outcome(error="budget"), 1), ["completion (budget)"])
        self.assertEqual(observable_difference(a, outcome(dead_stack="x"), 1), [])
        # The same store and the same call, the other way round.
        first = outcome(writes=((0x20000000, 1, 0),), calls=((8, 1),), order=b"wc")
        second = outcome(writes=((0x20000000, 1, 0),), calls=((8, 1),), order=b"cw")
        self.assertEqual(observable_difference(first, second, 1), ["order of effects"])
        self.assertEqual(observable_difference(first, first, 1), [])

    def test_a_retail_run_that_does_not_return_is_compared_as_sequences(self):
        poll, store, failed = (0x40002000, 4), (0x20000010, 4, 1), (8, 7)

        def run(order, **fields):
            # One log per kind of effect, and the order they happened in.
            logs = {"traffic": (poll,) * order.count("t"), "writes": (store,) * order.count("w"),
                    "calls": (failed,) * order.count("c")}
            return outcome(error="budget", order=order.encode(), **{**logs, **fields})

        cut = run("ctttt")

        def compare(late, early):
            return observable_difference(cut, late, 1, early)

        # The mutant ran twice as long and went on polling; after half the budget it had done less.
        self.assertEqual(compare(run("ctttttttt"), run("ctt")), [])
        # Registers and memory at the cut are not exit state.
        other = tuple(index + 1 for index in range(15))
        self.assertEqual(compare(run("ctttttttt", registers=other, ram="x"), run("ctt")), [])
        self.assertEqual(scratch_difference(cut, run("ctttt", registers=other, apsr=1 << 29), 1), frozenset())
        # A different effect.
        self.assertEqual(compare(run("ctttttttt", calls=((8, 5),)), run("ctt", calls=((8, 5),))), ["calls"])
        # A missing one: with twice the time the mutant has not done what retail did.
        self.assertEqual(compare(run("cttt"), run("ct")), ["peripheral traffic"])
        # One retail does not have, among the effects retail does have ...
        self.assertEqual(compare(run("cttwtttttt"), run("ct")), ["order of effects"])
        # ... or early in the run, where retail's whole budget shows none.
        self.assertEqual(compare(run("cttttw"), run("cttttw")), ["memory traffic"])
        # A mutant that returns or faults where retail keeps running differs in completion.
        self.assertEqual(observable_difference(cut, outcome(calls=(failed,), order=b"c"), 1),
                         ["completion (returns)"])
        self.assertEqual(observable_difference(cut, outcome(error="fault: x"), 1), ["completion (fault: x)"])

    def test_cut_traces_are_put_in_step_where_the_mutant_repeats_retail(self):
        from oracle.armv8m.linked_check import align_cut

        def trace(*pcs):
            return [(pc,) for pc in pcs]

        loop = (0x20, 0x22) * 5
        # No divergence within retail's horizon: the mutant is cut to the same length.
        self.assertEqual(align_cut(trace(0, 2, *loop), trace(0, 2, *loop, *loop)), 12)
        # One more instruction before a loop in the body, and before a call that never comes back.
        self.assertEqual(align_cut(trace(0, 2, *loop), trace(0, 2, 4, *loop, *loop)), 13)
        self.assertEqual(align_cut(trace(0, 2, 8), trace(0, 2, 4, 8)), 4)
        # Retail runs something the mutant skips.
        self.assertEqual(align_cut(trace(0, 2, 4, 6, *loop), trace(0, 2, *loop, *loop)), 12)
        # The mutant never does what retail went on to do, or stopped earlier.
        self.assertIsNone(align_cut(trace(0, 2, *loop), trace(0, 2, *(0x30, 0x32) * 10)))
        self.assertIsNone(align_cut(trace(0, 2, *loop), trace(0, 2, 0x20)))
        rule, basis = derive_rule(measured(differing={"r3"}, unaligned=1))
        self.assertIsNone(rule)
        self.assertIn("could not be put in step", basis)


FIRMWARE = """
 .syntax unified
 .arch armv8-m.main
 .thumb
 .section .vectors,"a"
 .word 0x20001000
 .word reset+1
 .text
 .thumb_func
 .type reset,%function
reset:
 bl subject
 cmp r0, #1
1: b 1b
 .size reset, .-reset
 .thumb_func
 .type helper,%function
helper:
 ands.w r0, r1, r2
 bx lr
 .size helper, .-helper
 .thumb_func
 .type subject,%function
subject:
 push {r4, r5, r6, r7, lr}
 sub sp, #12
 mov r4, r2
 mov r6, r0
 mov r7, r3
 lsls r3, r1, #29
 mov.w r0, #0x40000
 lsls r2, r4, #18
 and.w r2, r2, #0x40000
 str r2, [r6, #0]
 and.w r3, r1, #7
 adds r3, #6
 movs r5, #1
 lsls r5, r3
 add.w r5, r5, #-1
 str r5, [r6, #4]
 uxth r5, r1
 strh r5, [r6, #8]
 ldrb.w r2, [r6, #16]
 and.w r2, r2, #1
 str r2, [r6, #20]
 movs r5, #0
3:
 adds r5, #1
 cmp r5, #3
 bne 3b
 tst.w r1, #1
 beq 5f
 movs r3, #2
 nop
 b 6f
4:
 movs r3, #1
5:
 movs r2, #0
6:
 movs r3, #0
 cmp r7, #3
 bhi 2f
 mov r1, r4
 mov r2, r7
 bl helper
 str r0, [r6, #12]
1:
 movs r0, #0
 add sp, #12
 pop {r4, r5, r6, r7, lr}
 bx lr
2:
 movs r5, #9
 b 1b
 .size subject, .-subject
 .thumb_func
 .type itcheck,%function
itcheck:
 cmp r0, #0
 it hi
 ldrhi r3, [r1]
 cmp r2, #9
 b 1f
 nop
1:
 movs r0, #5
 bx lr
 .size itcheck, .-itcheck
 .thumb_func
 .type status,%function
status:
 movs r0, #0
 bx lr
 .size status, .-status
 .thumb_func
 .type action,%function
action:
 movs r0, #0
 bx lr
 .size action, .-action
 .thumb_func
 .type relink,%function
relink:
 push {r4, lr}
 mov r4, r0
 bl status
 cmp r0, #33
 beq 2f
1:
 mov r0, r4
 movs r0, #0
 pop {r4, pc}
2:
 ldr r3, =action
 movs r0, #2
 blx r3
 b 1b
 .pool
 .size relink, .-relink
 .thumb_func
 .type skiploop,%function
skiploop:
 push {r4, r5, r6, lr}
 movs r5, #0
 movs r4, #0
 movs r0, #0
3:
 cbnz r0, 4f
 bl status
 cbnz r0, 4f
 nop
4:
 adds r5, #1
 cmp r5, #3
5:
 add.w r4, r4, #2
 bne 3b
 pop {r4, r5, r6, pc}
 .size skiploop, .-skiploop
 .thumb_func
 .type gate,%function
gate:
 push {r4, lr}
 ldr r4, =0x20000200
 cbz r0, 2f
 movs r0, #1
 pop {r4, pc}
1:
 ldr r1, [r4]
 cbnz r1, 3f
2:
 movs r0, #0
 pop {r4, pc}
3:
 movs r0, #2
 pop {r4, pc}
 .pool
 .size gate, .-gate
 .thumb_func
 .type early,%function
early:
 push {r4, lr}
 ldr r4, =0x20000208
 ldr r1, [r4]
 cbz r0, 2f
 movs r0, #1
 pop {r4, pc}
1:
 nop
 cbnz r1, 3f
2:
 movs r0, #0
 pop {r4, pc}
3:
 movs r0, #2
 pop {r4, pc}
 .pool
 .size early, .-early
 .thumb_func
 .type spill,%function
spill:
 push {r4, lr}
 cbz r0, 2f
 movs r0, #1
 pop {r4, pc}
1:
 push {r0}
 pop {r1}
 nop
 cbnz r1, 3f
2:
 movs r0, #0
 pop {r4, pc}
3:
 movs r0, #2
 pop {r4, pc}
 .size spill, .-spill
 .thumb_func
 .type rate,%function
rate:
 ldr r0, =0x20000210
 ldr r0, [r0]
 bx lr
 .pool
 .size rate, .-rate
 .thumb_func
 .type ratio,%function
ratio:
 push {r4, lr}
 orr r4, r0, #1
 movs r1, #24
 bl rate
 cbz r0, 1f
 ldr r3, =4000000
 udiv r3, r3, r0
 add r4, r3
1:
 mov r0, r4
 pop {r4, pc}
 .pool
 .size ratio, .-ratio
 .thumb_func
 .type clip,%function
clip:
 eor r3, r1, r1, asr #31
 sub r3, r3, r1, asr #31
 uxtb r3, r3
 movs r2, #0
 cmp r3, #35
 ite hi
 movhi r0, #33
 movls r0, #0
 movs r3, #0
 bx lr
 .size clip, .-clip
 .thumb_func
 .type steady,%function
steady:
 ldr r0, =5000000
 bx lr
 .pool
 .size steady, .-steady
 .thumb_func
 .type ratio2,%function
ratio2:
 push {r4, lr}
 orr r4, r0, #1
 movs r1, #24
 bl steady
 cbz r0, 1f
 ldr r3, =4000000
 udiv r3, r3, r0
 add r4, r3
1:
 mov r0, r4
 pop {r4, pc}
 .pool
 .size ratio2, .-ratio2
 .thumb_func
 .type poll,%function
poll:
 ldr r1, =0x40002000
 str r0, [r1, #4]
1:
 ldr r2, [r1]
 b 1b
 .pool
 .size poll, .-poll
 .thumb_func
 .type check,%function
check:
 push {r4, lr}
 cbnz r0, 1f
 movs r0, #7
 b 2f
 movs r3, #1
 movs r3, #2
2:
 movs r3, #0
 bl poll
1:
 movs r0, #0
 pop {r4, pc}
 .size check, .-check
 .thumb_func
 .type spin,%function
spin:
 push {r4, lr}
 ldr r4, =0x40002000
 cbnz r0, 1f
 b 2f
 movs r3, #1
 movs r3, #2
2:
 ldr r2, [r4]
 b 2b
1:
 movs r0, #0
 pop {r4, pc}
 .pool
 .size spin, .-spin
 .thumb_func
 .type driver,%function
driver:
 push {r4, lr}
 bl relink
 cmp r0, #1
 bl skiploop
 cmp r0, #1
 bl gate
 cmp r0, #1
 bl spill
 cmp r0, #1
 bl early
 cmp r0, #1
 bl check
 cmp r0, #1
 bl spin
 cmp r0, #1
 bl ratio
 cmp r0, #1
 bl ratio2
 cmp r0, #1
 bl clip
 cmp r0, #1
 pop {r4, pc}
 .size driver, .-driver
 .thumb_func
 .type ramcaller,%function
ramcaller:
 push {r4, lr}
 str r1, [r0]
 ldr r3, =ramhelper
 movs r0, #5
 blx r3
 pop {r4, pc}
 .pool
 .size ramcaller, .-ramcaller
 .section .ramcode,"awx",%progbits
 .thumb_func
 .type ramhelper,%function
ramhelper:
 adds r0, #1
 bx lr
 .size ramhelper, .-ramhelper
"""
SCRIPT = """
SECTIONS {
  .vectors 0x0 : { *(.vectors) }
  .text 0x100 : { *(.text*) }
  .ramcode 0x20000100 : { *(.ramcode) }
  /DISCARD/ : { *(.ARM.*) *(.comment) }
}
"""
# (byte offset, bit): retail instruction, mutant instruction
SITES = {
    "scratch": ((3, 2), "sub sp, #12", "push {r0, r1, r7}"),
    "dead register": ((10, 0), "lsls r3, r1, #29", "lsls r2, r1, #29"),
    "dead flags": ((12, 4), "mov r0, #262144", "movs r0, #262144"),
    "cleared bits": ((20, 0), "and r2, r2, #262144", "and r2, r2, #264192"),
    "carry range": ((34, 6), "add r5, r5, #4294967295", "adc r5, r5, #4294967295"),
    "truncated": ((40, 7), "uxth r5, r1", "sxth r5, r1"),
    "masked load": ((45, 0), "ldrb r2, [r6, #16]", "ldrsb r2, [r6, #16]"),
    "loop bound": ((61, 1), "bne 146 <subject+0x38>", "bcc 0x146"),
    "detour": ((66, 0), "beq 15a <subject+0x4c>", "beq 0x158"),
    "compare range": ((80, 2), "cmp r7, #3", "cmp r7, #7"),
    "result": ((94, 0), "movs r0, #0", "movs r0, #1"),
    "secure return": ((102, 2), "bx lr", "bxns lr"),
    "unreached": ((104, 1), "movs r5, #9", "movs r5, #11"),
}
BOUNDS = {"34.6": "the shift count is 6..13", "61.1": "r5 counts 1..3", "80.2": "r7 is 0..3 at every caller"}


class LinkedFirmware(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from oracle.armv8m.linked_check import Checker
        from oracle.armv8m.linked_domains import Any, Buffer, Choice, Domain, Signed
        from oracle.armv8m.thumb_image import Image

        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        (folder / "firmware.S").write_text(FIRMWARE)
        (folder / "firmware.ld").write_text(SCRIPT)
        subprocess.run(["arm-none-eabi-gcc", "-nostdlib", "-march=armv8-m.main", "-mthumb",
                        f"-Wl,-T,{folder / 'firmware.ld'}", "-o", folder / "firmware.elf",
                        folder / "firmware.S"], check=True)
        cls.image = image = Image(folder / "firmware.elf")

        def checker(bounds):
            domain = Domain("subject", arguments=(Buffer(24), Any(), Any(), Choice((0, 1, 2, 3))), count=240,
                            bounds=bounds)
            return Checker(image, image, "subject", domain, 1)

        cls.plain = checker({})
        cls.bounded = checker(BOUNDS)

        def other(symbol, bounds, **options):
            domain = Domain(symbol, arguments=(Any(),), count=240, bounds=bounds, **options)
            return Checker(image, image, symbol, domain, 1)

        cls.other = staticmethod(other)

        def hanging(symbol, havoc_share=0):
            # Zero fails the body's check, and the linked failure path never returns.
            domain = Domain(symbol, arguments=(Choice((0, 1, 5)),), count=90, havoc_share=havoc_share, budget=2000)
            return Checker(image, image, symbol, domain, 1)

        cls.hanging = staticmethod(hanging)

        def clipped(bounds):
            # The second argument is a sign-extended byte, as the body's callers establish.
            domain = Domain("clip", arguments=(Any(), Signed(8)), count=240, bounds=bounds)
            return Checker(image, image, "clip", domain, 1)

        cls.clipped = staticmethod(clipped)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def row(self, name, checker=None):
        (byte, bit), retail, mutant = SITES[name]
        row = (checker or self.plain).measure(byte, bit)
        self.assertEqual((row["retail"], row["mutation"]), (retail, mutant), name)
        return row

    def test_each_rule_comes_from_its_measurement(self):
        for name, rule in (("dead register", "R-DEADREG"), ("dead flags", "R-FLAGS"),
                           ("cleared bits", "R-SAMEVAL"), ("truncated", "R-MOD"), ("masked load", "R-MOD"),
                           ("detour", "R-DEADREG")):
            with self.subTest(site=name):
                row = self.row(name)
                self.assertEqual(row["rule"], rule, row["basis"])
                self.assertEqual(row["killed"], 0)
                self.assertGreater(row["reached"], 0)
        self.assertEqual(self.row("dead register")["ever_differing"], ["r2", "r3"])
        self.assertEqual(self.row("cleared bits")["ever_differing"], [])
        self.assertEqual(self.row("truncated")["readers"], {"+0x2a:r5": "store"})
        self.assertEqual(self.row("masked load")["readers"], {"+0x30:r2": "data"})

    def test_diverged_runs_are_compared_from_their_join(self):
        row = self.row("detour")
        self.assertGreater(row["control_divergences"], 0)
        self.assertEqual(list(row["joins"]), ["+0x4c"])
        self.assertEqual(row["ever_differing"], ["Z", "r3"])
        self.assertEqual(row["walked_live"], [])

    def test_range_needs_its_stated_bound(self):
        for name in ("carry range", "loop bound", "compare range"):
            with self.subTest(site=name):
                row = self.row(name)
                self.assertIsNone(row["rule"])
                self.assertIn("stated bound", row["basis"])
                row = self.row(name, self.bounded)
                self.assertEqual(row["rule"], "R-RANGE", row["basis"])
                self.assertTrue(row["bound"])
        for name in ("carry range", "loop bound"):
            row = self.row(name)
            self.assertEqual(row["ever_differing"], [])
            self.assertIs(row["operands_exact"], False)
        compare = self.row("compare range")
        self.assertEqual(compare["readers"], {"+0x52:C": "conditional", "+0x52:Z": "conditional"})

    def test_observable_and_unreached_substitutions_get_no_rule(self):
        row = self.row("result", self.bounded)
        self.assertIsNone(row["rule"])
        self.assertGreater(row["killed"], 0)
        self.assertEqual(row["witness"]["differs"], ["r0"])
        row = self.row("unreached")
        self.assertIsNone(row["rule"])
        self.assertIn("unreached", row["basis"])

    @staticmethod
    def offset_of(checker, text, nth=0):
        from oracle.armv8m.linked_check import describe

        found = [pc for pc, instruction in sorted(checker.body.instructions.items())
                 if describe(instruction).startswith(text)]
        return found[nth] - checker.body.start

    def test_a_callee_that_returns_elsewhere_and_a_lone_decision_need_a_bound(self):
        # The shape of `blx r3` -> `bx r3` in the scheduler body.  `relink` calls `action` through a
        # pointer only after `status` returned 33.  With BX the linked `action` returns through the
        # LR of `bl status`, so the mutant runs `cmp r0, #33; beq` once more, on the action's
        # result.  The linked action returns 0 and the runs rejoin with only LR and flags
        # differing; an action that returned 33 would be called again.
        options = {"pointed": ("action",), "real": ("action",)}
        plain = self.other("relink", {}, **options)
        self.addCleanup(plain.folder.cleanup)
        byte = self.offset_of(plain, "blx r3")
        row = plain.measure(byte, 7)
        self.assertEqual((row["retail"], row["mutation"]), ("blx r3", "bx r3"))
        self.assertEqual(row["killed"], 0)
        self.assertGreater(row["control_divergences"], 0)
        self.assertIsNone(row["rule"])
        self.assertIn("returns into the body", row["basis"])
        compare = self.offset_of(plain, "cmp r0, #33")
        self.assertEqual(list(row["returns_elsewhere"]), [f"+{byte:#x} -> +{compare:#x}"])
        dependent = {name: found for name, found in row["decisions"].items() if "depends" in found}
        self.assertEqual(list(dependent), [f"mutant +{compare + 2:#x} #0"])
        found = dependent[f"mutant +{compare + 2:#x} #0"]["depends"]
        self.assertEqual((found["input"], found["value"]),
                         (f"r0 after the transfer out of the body at +{byte:#x} #0", 33))
        self.assertIn("calls", found["differs"])
        # Either finding alone withholds the label.
        for field in ("returns", "dependent"):
            kept = measured(differing={"lr"}, **{field: {(byte, compare): 1} if field == "returns" else [found]})
            self.assertIsNone(derive_rule(kept)[0])
        bounded = self.other("relink", {f"{byte}.7": "the action is the linked one and returns 0"}, **options)
        self.addCleanup(bounded.folder.cleanup)
        self.assertEqual(bounded.measure(byte, 7)["rule"], "R-RANGE")

    def test_a_lone_decision_that_goes_both_ways_is_measured(self):
        # The shape of the retargeted `cbnz` in the address-configuration body.  After a non-zero
        # status the mutant skips `adds r5, #1; cmp r5, #3`, so its `bne` reads the callee's
        # flags: the loop runs one more trip or ends early.  Either way r4 and r5 are restored.
        checker = self.other("skiploop", {})
        self.addCleanup(checker.folder.cleanup)
        byte = self.offset_of(checker, "cbnz r0", 1)
        row = checker.measure(byte, 4)
        self.assertEqual(row["mutation"].split(",")[0], "cbnz r0")
        self.assertNotEqual(row["mutation"], row["retail"])
        self.assertGreater(row["control_divergences"], 0)
        self.assertEqual(row["killed"], 0)
        # In the trips both runs share before they rejoin, the loop's own increments and its
        # compare read the counters that differ.  A difference that is read is not a dead
        # register, so the label needs the stated reason that the trips do not matter.
        self.assertIsNone(row["rule"])
        self.assertIn("a difference is read", row["basis"])
        self.assertEqual(set(row["readers"].values()), {"data"})
        self.assertTrue({name.split(":")[1] for name in row["readers"]} <= {"r4", "r5"})
        bounded = self.other("skiploop", {f"{byte}.4": "the trips only count; r4 and r5 are restored"})
        self.addCleanup(bounded.folder.cleanup)
        self.assertEqual(bounded.measure(byte, 4)["rule"], "R-RANGE")
        branch = self.offset_of(checker, "bne")
        first = row["decisions"][f"mutant +{branch:#x} #0"]
        self.assertEqual(len(first["outcomes"]), 2)
        call = self.offset_of(checker, "bl ")
        self.assertEqual(first["inputs"], [f"flags after the transfer out of the body at +{call:#x} #0"])
        self.assertEqual((first["varied"] > 0, first["finding"]), (True, "no varied input changes the result"))
        # Later trips of the same branch read the loop counter, as in retail.
        self.assertIn("it rests on constants only", {found["finding"] for found in row["decisions"].values()})
        self.assertFalse([found for found in row["decisions"].values() if "depends" in found])
        self.assertEqual(row["returns_elsewhere"], {})

    def test_a_lone_decision_on_a_word_retail_never_loads_needs_a_bound(self):
        # The retargeted `cbz` sends the mutant through `ldr r1, [r4]; cbnz r1`.  Retail never loads
        # that word, so no case varies it: it is zero, the branch is not taken and only the scratch
        # r1 differs.  With any other value there the mutant returns 2.
        plain = self.other("gate", {})
        self.addCleanup(plain.folder.cleanup)
        byte = self.offset_of(plain, "cbz r0")
        row = plain.measure(byte, 4)
        self.assertEqual(row["mutation"].split(",")[0], "cbz r0")
        self.assertEqual((row["killed"], row["ever_differing"]), (0, ["r1"]))
        self.assertGreater(row["control_divergences"], 0)
        self.assertIsNone(row["rule"])
        self.assertIn("only one run takes", row["basis"])
        load = self.offset_of(plain, "ldr r1")
        found = row["decisions"][f"mutant +{load + 2:#x} #0"]
        self.assertEqual(found["inputs"], [f"the 4-byte word at 0x20000200 that +{load:#x} loads"])
        self.assertEqual(found["depends"]["differs"], ["r0"])
        self.assertEqual(row["effects_before_join"][f"mutant +{load:#x} load"], row["control_divergences"])
        self.assertNotIn(f"retail +{load:#x} load", row["effects_before_join"])
        bounded = self.other("gate", {f"{byte}.4": "the word is zero: the image has no writer of it"})
        self.addCleanup(bounded.folder.cleanup)
        self.assertEqual(bounded.measure(byte, 4)["rule"], "R-RANGE")

    def test_a_lone_decision_on_a_word_loaded_before_the_runs_part_needs_a_bound(self):
        # Both runs load the word; only the mutant decides on it.  The domain keeps the word at its
        # linked zero, so no register or flag ever differs, and without the varied word the forms
        # would look the same for every input.
        options = {"frozen": ((0x20000208, 0x2000020c),)}
        plain = self.other("early", {}, **options)
        self.addCleanup(plain.folder.cleanup)
        byte = self.offset_of(plain, "cbz r0")
        row = plain.measure(byte, 4)
        self.assertEqual(row["mutation"].split(",")[0], "cbz r0")
        self.assertEqual((row["killed"], row["ever_differing"]), (0, []))
        self.assertGreater(row["control_divergences"], 0)
        self.assertIsNone(row["rule"])
        load = self.offset_of(plain, "ldr r1")
        found = row["decisions"][f"mutant +{self.offset_of(plain, 'cbnz r1'):#x} #0"]
        self.assertEqual(found["inputs"], [f"the 4-byte word at 0x20000208 that +{load:#x} loads"])
        self.assertEqual(found["depends"]["differs"], ["r0"])
        bounded = self.other("early", {f"{byte}.4": "the word is zero in this build"}, **options)
        self.addCleanup(bounded.folder.cleanup)
        self.assertEqual(bounded.measure(byte, 4)["rule"], "R-RANGE")

    def test_a_lone_decision_whose_input_cannot_be_traced_needs_a_bound(self):
        # Here the mutant's own stretch passes the value through the stack, which the checker does
        # not follow.  It says so instead of calling r1 dead.
        checker = self.other("spill", {})
        self.addCleanup(checker.folder.cleanup)
        byte = self.offset_of(checker, "cbz r0")
        row = checker.measure(byte, 5)
        self.assertEqual(row["mutation"].split(",")[0], "cbz r0")
        self.assertGreater(row["control_divergences"], 0)
        self.assertEqual(row["killed"], 0)
        self.assertIsNone(row["rule"])
        decision = self.offset_of(checker, "cbnz r1")
        self.assertEqual(row["decisions"][f"mutant +{decision:#x} #0"]["finding"], "its inputs could not be traced")

    def test_a_dead_extra_register_does_not_hide_a_lost_truncation(self):
        # The RSSI-offset shape: r3 is the absolute value of a sign-extended byte, 0..128, and
        # retail's `uxtb r3, r3` changes nothing.  The mutant writes r2 instead, which is dead, and
        # leaves r3 untruncated.  On the domain only r2 differs.  For |r1| >= 256 the results do.
        plain = self.clipped({})
        self.addCleanup(plain.folder.cleanup)
        byte = self.offset_of(plain, "uxtb r3")
        row = plain.measure(byte, 0)
        self.assertEqual(row["mutation"], "uxtb r2, r3")
        self.assertEqual((row["killed"], row["ever_differing"], row["walked_live"]), (0, ["r2"], []))
        self.assertIs(row["operands_exact"], False)
        self.assertIn("r3", row["operands"]["essential"])
        self.assertIn("they agree only over a range", row["operands"]["finding"])
        self.assertIsNone(row["rule"])
        self.assertIn("only r2 differs on the cases, but the forms agree in everything else only over a range",
                      row["basis"])
        bounded = self.clipped({f"{byte}.0": "r3 is the absolute value of a sign-extended byte, 0..128"})
        self.addCleanup(bounded.folder.cleanup)
        self.assertEqual(bounded.measure(byte, 0)["rule"], "R-RANGE")
        # A dead extra write that loses nothing stays a dead-register claim: the compare that also
        # writes its difference to r3, which the body overwrites before it returns.
        compare = self.offset_of(plain, "cmp r3, #35")
        row = plain.measure(compare + 1, 4)
        self.assertEqual(row["mutation"], "subs r3, #35")
        self.assertEqual(row["ever_differing"], ["r3"])
        self.assertIs(row["operands_exact"], True)
        self.assertEqual(row["rule"], "R-DEADREG")

    def test_a_divide_by_zero_that_only_one_run_executes_needs_a_bound(self):
        # `rate` is linked in every case and returns a RAM word.  Retail skips the division for a
        # zero rate.  `cbz r4` never branches, because r4 is odd, so the mutant divides by zero
        # there.  That gives 0 and the same result only while the division trap is off.
        options = {"real": ("rate",)}
        plain = self.other("ratio", {}, **options)
        self.addCleanup(plain.folder.cleanup)
        byte = self.offset_of(plain, "cbz r0")
        row = plain.measure(byte, 2)
        self.assertEqual(row["mutation"].split(",")[0], "cbz r4")
        self.assertEqual((row["killed"], row["ever_differing"]), (0, ["r3"]))
        divide = self.offset_of(plain, "udiv")
        self.assertEqual(list(row["divides_by_zero_in_one_run"]), [f"mutant +{divide:#x}"])
        self.assertIsNone(row["rule"])
        self.assertIn("division trap", row["basis"])
        self.assertNotIn("depends", row["changed_decision"])
        bounded = self.other("ratio", {f"{byte}.2": "r4 is odd; the division trap is off"}, **options)
        self.addCleanup(bounded.folder.cleanup)
        self.assertEqual(bounded.measure(byte, 2)["rule"], "R-RANGE")

    def test_a_changed_decision_is_varied_on_what_the_other_form_reads(self):
        # `cbz r1` decides on what `rate` leaves in r1.  The linked `rate` does not write r1, which
        # the body set to 24, so no case shows the mutant skipping a division that retail does.
        # Varying r1 after the call does.
        checker = self.other("ratio", {}, real=("rate",))
        self.addCleanup(checker.folder.cleanup)
        byte = self.offset_of(checker, "cbz r0")
        row = checker.measure(byte, 0)
        self.assertEqual(row["mutation"].split(",")[0], "cbz r1")
        self.assertEqual(row["killed"], 0)
        self.assertIsNone(row["rule"])
        call = self.offset_of(checker, "bl ")
        found = row["changed_decision"]["depends"]
        self.assertEqual((found["input"], found["value"]),
                         (f"r1 after the transfer out of the body at +{call:#x} #0", 0))
        self.assertEqual(found["differs"], ["r0"])

    def test_the_two_forms_of_a_changed_decision_are_varied_together(self):
        # Here the linked callee returns a constant above the dividend, so the quotient is 0 and
        # skipping the division or not is the same on every case, and for every single varied
        # input.  The forms part only for a small r0 together with a zero r1.
        options = {"real": ("steady",)}
        plain = self.other("ratio2", {}, **options)
        self.addCleanup(plain.folder.cleanup)
        byte = self.offset_of(plain, "cbz r0")
        row = plain.measure(byte, 0)
        self.assertEqual(row["mutation"].split(",")[0], "cbz r1")
        self.assertEqual((row["killed"], row["control_divergences"], row["ever_differing"]), (0, 0, []))
        self.assertEqual(row["divides_by_zero_in_one_run"], {})
        self.assertIsNone(row["rule"])
        found = row["changed_decision"]
        self.assertGreater(found["pairs_varied"], 0)
        call = self.offset_of(plain, "bl ")
        self.assertIn(f"r0 after the transfer out of the body at +{call:#x} #0 = ", found["depends"]["input"])
        self.assertIn(f"r1 after the transfer out of the body at +{call:#x} #0 = 0x0", found["depends"]["input"])
        self.assertEqual(found["depends"]["differs"], ["r0"])
        bounded = self.other("ratio2", {f"{byte}.0": "the linked callee does not write r1, which is 24"}, **options)
        self.addCleanup(bounded.folder.cleanup)
        self.assertEqual(bounded.measure(byte, 0)["rule"], "R-RANGE")

    def test_a_run_that_does_not_return_is_compared_on_what_it_does(self):
        # `check` calls a linked function that stores the failure code to a device and then polls
        # it forever.  Both runs are cut, at unrelated points.  In one case of three the callee is
        # an arbitrary one, which returns.
        checker = self.hanging("check", havoc_share=3)
        self.addCleanup(checker.folder.cleanup)
        stuck = sum(1 for outcome in checker.outcomes if outcome.error)
        failing = sum(1 for case in checker.cases if case.registers[0] == 0)
        self.assertTrue(0 < stuck < failing < len(checker.cases))
        # One more instruction before the call: the mutant polls once less within the same
        # budget.  That is not a difference; r3 is, and it dies at the next instruction.
        byte = self.offset_of(checker, "b ")
        row = checker.measure(byte, 0)
        self.assertEqual((row["retail"].split()[0], row["mutation"].split()[0]), ("b", "b"))
        self.assertEqual((row["killed"], row["cut_runs_not_put_in_step"]), (0, 0))
        self.assertEqual(row["control_divergences"], failing)
        self.assertEqual(row["joins"], {f"+{self.offset_of(checker, 'movs r3, #0'):#x}": failing})
        self.assertEqual((row["rule"], row["ever_differing"]), ("R-DEADREG", ["r3"]))
        self.assertIsNone(checker.kills(byte, 0))
        # The failure code reaches the callee and the device: a difference before the cut.
        code = self.offset_of(checker, "movs r0, #7")
        row = checker.measure(code, 1)
        self.assertEqual(row["mutation"], "movs r0, #5")
        self.assertEqual(row["killed"], failing)
        self.assertIn("calls", row["witness"]["differs"])
        self.assertIn("calls", checker.kills(code, 1)["differs"])
        linked = self.hanging("check")
        self.addCleanup(linked.folder.cleanup)
        self.assertEqual(linked.kills(code, 1)["differs"], ["peripheral traffic", "calls"])
        # Inverting the check returns where retail hangs, and hangs where retail returns.
        row = checker.measure(self.offset_of(checker, "cbnz r0") + 1, 3)
        self.assertEqual(row["mutation"].split(",")[0], "cbz r0")
        self.assertEqual(row["killed"], len(checker.cases))
        self.assertIn(row["witness"]["differs"][0], ("completion (returns)", "completion (budget)"))

    def test_a_loop_in_the_body_that_never_ends_is_put_in_step(self):
        checker = self.hanging("spin")
        self.addCleanup(checker.folder.cleanup)
        stuck = sum(1 for outcome in checker.outcomes if outcome.error)
        self.assertGreater(stuck, 0)
        row = checker.measure(self.offset_of(checker, "b "), 0)
        self.assertEqual((row["killed"], row["cut_runs_not_put_in_step"]), (0, 0))
        self.assertEqual(row["control_divergences"], stuck)
        self.assertEqual(row["joins"], {f"+{self.offset_of(checker, 'ldr r2'):#x}": stuck})
        self.assertIn("r3", row["ever_differing"])
        self.assertEqual(row["walked_live"], [])
        # No run that returns reaches the changed branch, so its operands cannot be varied:
        # the dead register is not enough for a label.
        self.assertEqual(row["operands"]["finding"], "the site is reached only in runs that do not return")
        self.assertIsNone(row["rule"])
        self.assertIn("the operand analysis is missing", row["basis"])

    def test_rules_this_checker_does_not_measure_get_no_label(self):
        row = self.row("scratch")
        self.assertIsNone(row["rule"])
        self.assertIn("R-SCRATCH", row["basis"])
        self.assertGreater(row["dead_stack_differs"], 0)
        row = self.row("secure return")
        self.assertIsNone(row["rule"])
        self.assertIn("R-BXNS", row["basis"])

    def test_untraced_kill_pass_agrees(self):
        self.assertEqual(self.plain.kills(*SITES["result"][0])["differs"], ["r0"])
        for name in ("dead register", "dead flags", "cleared bits", "carry range", "truncated", "masked load",
                     "loop bound", "detour", "compare range", "scratch"):
            self.assertIsNone(self.plain.kills(*SITES[name][0]), name)

    def test_code_in_ram_is_restored_between_runs(self):
        from oracle.armv8m.linked_engine import SCRATCH, Case, Machine

        machine = Machine([(address, data) for address, data, _ in self.image.sections])
        entry = self.image.symbol_address("ramcaller")
        helper = self.image.symbol_address("ramhelper")

        def call(target, word):
            return machine.run(entry, Case((target, word, *range(11)))).registers[0]

        self.assertEqual(call(SCRATCH, 0), 6)
        # `adds r0, #2; bx lr` stored over the RAM function is what that run executes ...
        self.assertEqual(call(helper, 0x47703002), 7)
        # ... and the next run gets the image's function back, not code translated from the overwrite.
        self.assertEqual(call(SCRATCH, 0), 6)

    def test_memory_hooks_leave_no_stale_it_state(self):
        from oracle.armv8m.linked_engine import RAM_BASE, Case, Machine

        # `ldrhi` inside an IT block reads a peripheral or learned RAM word through a hook.
        # A later `cmp` makes HI false, and the first instruction after the branch must still run.
        entry = self.image.symbol_address("itcheck")
        sections = [(address, data) for address, data, _ in self.image.sections]
        for options, pointer in (({}, 0x40000000), ({"learn": True}, RAM_BASE + 0x400),
                                 ({"body": (entry, entry + 16)}, 0x50000040)):
            machine = Machine(sections, **options)
            for attempt in ("first access maps the page", "page already mapped"):
                with self.subTest(options=options, attempt=attempt):
                    outcome = machine.run(entry, Case((1, pointer, 0, *range(10))), reads=set() if options else None,
                                          trace="body" in options)
                    self.assertIsNone(outcome.error)
                    self.assertEqual(outcome.registers[0], 5)

    def test_tracing_does_not_change_a_run(self):
        from oracle.armv8m.linked_check import observable_difference as differs

        checker = self.plain
        for case, traced in zip(checker.cases[:40], checker.outcomes[:40]):
            plain = checker.machine.run(checker.body.start, case)
            self.assertEqual(differs(traced, plain, 1), [])
            self.assertEqual((traced.registers, traced.apsr), (plain.registers, plain.apsr))


_needs.apply(globals())

if __name__ == "__main__":
    unittest.main()
