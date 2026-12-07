# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0

from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from oracle.armv8m.survivor_check import ReturnProof, measured_effect_rule, mechanical_rule
from oracle.armv8m.thumb_flow import AAPCS_RETURN, Instruction, TableBranch, analyze, parse_listing, summarize


def instruction(pc, op, *operands, predicate="", literal=None, size=2):
    return Instruction(pc, size, op, operands, predicate, literal)


def instructions(*rows):
    return {item.pc: item for item in rows}


class ThumbSurvivors(unittest.TestCase):
    def decide(self, body, original, mutant, **options):
        flow = analyze(body, 0, exits=AAPCS_RETURN | {"r0"})
        return mechanical_rule(flow, original, mutant, body=body, **options)

    def test_review_rule_is_determined_by_the_measured_effect(self):
        cases = (
            ({"value_equal": True}, "R-SAMEVAL"),
            ({"value_equal": True, "range_bound": True}, "R-RANGE"),
            ({"dead_registers": {"r3"}}, "R-DEADREG"),
            ({"dead_flags": {"N", "Z"}}, "R-FLAGS"),
            ({"modulus": True}, "R-MOD"),
        )
        for measured, expected in cases:
            with self.subTest(measured=measured):
                self.assertEqual(measured_effect_rule(**measured), expected)
        with self.assertRaises(ValueError):
            measured_effect_rule()
        with self.assertRaises(ValueError):
            measured_effect_rule(range_bound=True)

    def test_discarded_widening_is_modulus_not_same_value(self):
        self.assertEqual(measured_effect_rule(modulus=True), "R-MOD")

    def test_narrowing_load_equality_records_its_range_assumption(self):
        self.assertEqual(measured_effect_rule(value_equal=True), "R-SAMEVAL")
        self.assertEqual(measured_effect_rule(value_equal=True, range_bound=True), "R-RANGE")

    def test_flag_written_before_conditional_branch(self):
        original = instruction(0, "mov", "r0", "r1")
        mutant = instruction(0, "movs", "r0", "r1")
        body = instructions(original, instruction(2, "cmp", "r0", "#0"),
                            instruction(4, "b", "8", predicate="eq"),
                            instruction(6, "mov", "r0", "r2"), instruction(8, "bx", "lr"))
        self.assertEqual(self.decide(body, original, mutant)["rule"], "R-FLAGS")

    def test_live_flag_at_branch_rejects(self):
        original = instruction(0, "mov", "r0", "r1")
        mutant = instruction(0, "movs", "r0", "r1")
        body = instructions(original, instruction(2, "b", "6", predicate="eq"),
                            instruction(4, "mov", "r0", "r2"), instruction(6, "bx", "lr"))
        self.assertEqual(self.decide(body, original, mutant)["reason"], "a changed flag is live")

    def test_carry_used_by_adc_rejects(self):
        original = instruction(0, "add", "r1", "r2", "#1", size=4)
        mutant = instruction(0, "adds", "r1", "r2", "#1", size=4)
        body = instructions(original, instruction(4, "adc", "r0", "r2", "#0", size=4),
                            instruction(8, "bx", "lr"))
        self.assertIn("C", self.decide(body, original, mutant)["live_after"])
        self.assertNotIn("rule", self.decide(body, original, mutant))

    def test_variable_shift_can_preserve_carry(self):
        original = instruction(0, "add", "r1", "r2", "#1", size=4)
        mutant = instruction(0, "adds", "r1", "r2", "#1", size=4)
        body = instructions(original, instruction(4, "lsls", "r1", "r2"),
                            instruction(6, "adc", "r0", "r2", "#0", size=4),
                            instruction(10, "bx", "lr"))
        self.assertIn("C", self.decide(body, original, mutant)["live_after"])

    def test_register_shift_can_pass_carry_back_to_the_caller(self):
        original = instruction(0, "add", "r1", "r2", "#1", size=4)
        mutant = instruction(0, "adds", "r1", "r2", "#1", size=4)
        caller = instructions(original, instruction(4, "bl", "100", size=4),
                              instruction(8, "adc", "r0", "r2", "#0", size=4), instruction(12, "bx", "lr"))
        for count in ("r2", "#9"):
            with self.subTest(count=count):
                callee = instructions(instruction(0x100, "lsls", "r3", "r2", count),
                                      instruction(0x102, "bx", "lr"))
                flow = analyze(caller, 0, exits=AAPCS_RETURN | {"r0"}, callees={0x100: summarize(callee, 0x100)})
                result = mechanical_rule(flow, original, mutant)
                if count == "r2":
                    self.assertEqual(result["reason"], "a changed flag is live")
                else:
                    self.assertEqual(result["rule"], "R-FLAGS")

    def test_rotate_with_extend_reads_carry_before_comparing(self):
        original = instruction(0, "add", "r1", "r2", "#1", size=4)
        change = instruction(0, "adds", "r1", "r2", "#1", size=4)
        body = instructions(original, instruction(4, "cmp", "r0", "r2", "rrx", size=4),
                            instruction(8, "b", "c", predicate="eq"),
                            instruction(10, "movs", "r0", "#0"), instruction(12, "bx", "lr"))
        self.assertEqual(self.decide(body, original, change)["reason"], "a changed flag is live")

    def test_it_reads_flags_and_may_skip_write(self):
        original = instruction(0, "mov", "r2", "r1")
        body = instructions(original, instruction(2, "it", "eq"),
                            instruction(4, "mov", "r2", "r1", predicate="eq"),
                            instruction(6, "mov", "r0", "r2"), instruction(8, "bx", "lr"))
        mutation = instruction(0, "mov", "r3", "r1")
        self.assertEqual(self.decide(body, original, mutation)["reason"], "a changed register is live")
        self.assertEqual(self.decide(body, original, instruction(0, "movs", "r2", "r1"))["reason"],
                         "a changed flag is live")

    def test_loop_carried_register_is_live(self):
        original = instruction(0, "mov", "r2", "r1")
        body = instructions(original, instruction(2, "cbz", "r2", "6"),
                            instruction(4, "b", "2"), instruction(6, "bx", "lr"))
        mutation = instruction(0, "mov", "r3", "r1")
        self.assertEqual(self.decide(body, original, mutation)["reason"], "a changed register is live")

    def test_unshifted_logical_flags_preserve_live_carry(self):
        for shifter in ((), ("lsl #1",)):
            with self.subTest(shifter=shifter):
                original = instruction(0, "and", "r2", "r0", "r1", *shifter, size=4)
                mutant = instruction(0, "ands", "r2", "r0", "r1", *shifter, size=4)
                body = instructions(original, instruction(4, "adc", "r0", "r2", "#0", size=4),
                                    instruction(8, "bx", "lr"))
                decision = self.decide(body, original, mutant)
                if shifter:
                    self.assertEqual(decision["reason"], "a changed flag is live")
                else:
                    self.assertEqual(decision["rule"], "R-FLAGS")

    def test_store_double_with_negative_zero_addresses_the_same_words(self):
        original = instruction(0, "strd", "r2", "r1", "[sp]", size=4)
        body = instructions(original, instruction(4, "bx", "lr"))
        mutation = instruction(0, "strd", "r2", "r1", "[sp, #-0]", size=4)
        self.assertEqual(self.decide(body, original, mutation)["rule"], "R-SAMEVAL")
        for address in ("[sp, #-4]", "[sp, #-0]!"):
            with self.subTest(address=address):
                different = instruction(0, "strd", "r2", "r1", address, size=4)
                self.assertNotIn("rule", self.decide(body, original, different))

    def test_store_double_writeback_tracks_the_base_not_the_stored_values(self):
        original = instruction(0, "strd", "r4", "r3", "[r5, #16]", size=4)
        mutant = instruction(0, "strd", "r4", "r3", "[r5, #16]!", size=4)
        use = instruction(4, "mov", "r0", "r5")
        restore = instruction(6, "pop", "{r5, pc}")
        live = self.decide(instructions(original, use, restore), original, mutant)
        self.assertEqual(live["affected"], ["r5"])
        self.assertNotIn("rule", live)

        use_stored = replace(use, operands=("r0", "r4"))
        dead = self.decide(instructions(original, use_stored, restore), original, mutant)
        self.assertEqual(dead["affected"], ["r5"])
        self.assertEqual(dead["rule"], "R-DEADREG")

    def test_store_address_can_use_a_proven_equal_base_register(self):
        original = instruction(4, "strh", "r2", "[r0, #62]")
        mutation = instruction(4, "strh", "r2", "[r4, #62]")
        body = instructions(instruction(0, "mov", "r4", "r0"), instruction(2, "nop"), original,
                            instruction(6, "bx", "lr"))
        decision = self.decide(body, original, mutation)
        self.assertEqual(decision["rule"], "R-SAMEVAL")
        self.assertEqual(decision["base_copy"], 0)
        flow = analyze(body, 0, entries=(4,))
        self.assertNotIn("rule", mechanical_rule(flow, original, mutation, body=body, entries=(4,)))
        body[2] = instruction(2, "mov", "r4", "r1")
        self.assertNotIn("rule", self.decide(body, original, mutation))

    def test_liveness_starting_inside_it_reads_the_remaining_condition(self):
        body = parse_listing(
            "   0: bf4c\tite mi\n"
            "   2: 460a\tmovmi r2, r1\n"
            "   4: 461a\tmovpl r2, r3\n"
            "   6: 4770\tbx lr\n"
        )
        continuation = analyze(body, 4, exits=frozenset())
        self.assertIn("N", continuation.live_in[4])
        self.assertNotIn(0, continuation.reachable)

    def test_call_overwrites_old_link_register_but_preserves_target_reads(self):
        callee = instructions(instruction(0x100, "push", "{lr}"), instruction(0x102, "pop", "{pc}"))
        summary = summarize(callee, 0x100)
        self.assertIn("lr", summary.reads)
        continuation = instruction(4, "mov", "r0", "lr")
        stack_return = instruction(6, "pop", "{pc}")
        for call, indirect in ((instruction(0, "bl", "100", size=4), {}),
                               (instruction(0, "blx", "lr", size=4), {0: 0x100})):
            with self.subTest(call=call.op):
                flow = analyze(instructions(call, continuation, stack_return), 0, exits=frozenset(),
                               callees={0x100: summary}, indirect=indirect)
                self.assertIn("lr", flow.live_out[0])
                self.assertEqual("lr" in flow.live_in[0], call.op == "blx")

    def test_branch_to_link_register_reads_the_return_address(self):
        for op in ("bx", "bxns"):
            with self.subTest(op=op):
                flow = analyze(instructions(instruction(0, op, "lr")), 0, exits=frozenset())
                self.assertEqual(flow.live_in[0], {"lr"})

    def test_private_saved_registers_survive_a_callee_but_scratch_pushes_are_reads(self):
        for push in (instruction(0, "push", "{r0-r5, r12, lr}"),
                     instruction(0, "stmdb", "sp!", "{r0-r5, r12, lr}", size=4)):
            with self.subTest(push=push.op):
                overwrite = instruction(push.next, "movs", "r4", "#0")
                leave = instruction(overwrite.next, "pop", "{r0-r5, r12, pc}")
                leaf = instructions(push, overwrite, leave)
                summary = summarize(leaf, 0)
                self.assertNotIn("r4", summary.reads | summary.writes)
                self.assertTrue({"r0", "r1", "r2", "r3", "r12"} <= summary.reads)
                self.assertIn("lr", summary.reads)
                caller = instructions(instruction(0, "bl", "100", size=4),
                                      instruction(4, "mov", "r0", "r4"), instruction(6, "pop", "{pc}"))
                flow = analyze(caller, 0, callees={0x100: summary})
                self.assertIn("r4", flow.live_in[0])
                leaf[overwrite.pc] = replace(overwrite, op="mov", operands=("r0", "r4"))
                self.assertIn("r4", summarize(leaf, 0).reads)
                leaf[overwrite.pc] = replace(overwrite, op="ldr", operands=("r0", "[sp, #4]"))
                self.assertIn("r4", summarize(leaf, 0).reads)
                leaf[overwrite.pc] = overwrite
                leaf[leave.pc] = replace(leave, operands=("{r2, r4, pc}",))
                self.assertIn("r4", summarize(leaf, 0).reads)

    def test_stack_loads_to_pc_do_not_fall_through(self):
        compare = instruction(0, "cmp", "r0", "#0")
        for stack_return in (
            instruction(2, "ldr", "pc", "[sp]", "#4", size=4),
            instruction(2, "ldr", "pc", "[sp]", "#8", size=4),
            instruction(2, "ldr", "pc", "[sp]", "#12", size=4),
            instruction(2, "ldr", "pc", "[sp]", "#252", size=4),
            instruction(2, "pop", "{r4, pc}"),
            instruction(2, "ldmia", "sp!", "{r4, pc}", size=4),
        ):
            with self.subTest(stack_return=stack_return):
                following_body = instruction(stack_return.next, "adc", "r0", "r0", "#0", size=4)
                body = instructions(compare, stack_return, following_body)
                flow = analyze(body, 0, exits=AAPCS_RETURN | {"r2"})
                self.assertFalse(flow.unknown_flow)
                self.assertNotIn(following_body.pc, flow.reachable)
                self.assertIn("r2", flow.live_in[stack_return.pc])
                self.assertIn("C", summarize(body, 0).writes)

                skip = replace(stack_return, predicate="eq")
                continuation = instruction(following_body.next, "bx", "lr")
                flow = analyze(instructions(compare, skip, following_body, continuation), 0)
                self.assertEqual(flow.successors[skip.pc], (following_body.pc,))
                self.assertIn("C", flow.live_in[skip.pc])
        for indirect in (
            instruction(2, "ldr", "pc", "[r0]", size=4),
            instruction(2, "ldr", "pc", "[sp, #8]", size=4),
            instruction(2, "ldr", "pc", "[sp, #-4]!", size=4),
            instruction(2, "ldr", "pc", "[sp]", "#-4", size=4),
            instruction(2, "ldr", "pc", "[sp]", "#3", size=4),
            instruction(2, "ldmia", "r0!", "{r4, pc}", size=4),
        ):
            with self.subTest(indirect=indirect):
                following = instruction(indirect.next, "nop")
                flow = analyze(instructions(compare, indirect, following), 0)
                self.assertTrue(flow.unknown_flow)
                self.assertNotIn(following.pc, flow.reachable)
                self.assertIn("C", flow.live_in[indirect.pc])
        nonreturn = instruction(2, "pop", "{r4}")
        following = instruction(nonreturn.next, "adc", "r0", "r0", "#0", size=4)
        self.assertIn(following.pc, analyze(instructions(compare, nonreturn, following), 0).reachable)

    def test_two_dead_registers(self):
        original = instruction(0, "mov", "r2", "r1")
        body = instructions(original, instruction(2, "bx", "lr"))
        mutation = instruction(0, "mov", "r3", "r1")
        self.assertEqual(self.decide(body, original, mutation)["rule"], "R-DEADREG")
        self.assertNotIn("rule", self.decide(body, original, instruction(0, "mov", "r4", "r1")))

    def test_dead_unflagged_result_can_change(self):
        original = instruction(0, "and", "r2", "r0", "#3", size=4)
        change = instruction(0, "and", "r2", "r0", "#1", size=4)
        body = instructions(original, instruction(4, "bx", "lr"))
        self.assertEqual(self.decide(body, original, change)["rule"], "R-DEADREG")
        with_use = instructions(original, instruction(4, "mov", "r0", "r2"), instruction(6, "bx", "lr"))
        self.assertEqual(self.decide(with_use, original, change)["reason"], "a changed register is live")

    def test_compare_to_subtraction(self):
        original = instruction(0, "cmp", "r2", "#4")
        change = instruction(0, "subs", "r2", "#4")
        branch = instruction(2, "b", "6", predicate="eq")
        body = instructions(original, branch, instruction(4, "mov", "r0", "r1"), instruction(6, "bx", "lr"))
        self.assertEqual(self.decide(body, original, change)["rule"], "R-DEADREG")
        with_use = instructions(original, branch, instruction(4, "mov", "r0", "r2"), instruction(6, "bx", "lr"))
        self.assertEqual(self.decide(with_use, original, change)["reason"], "the subtraction result is live")
        different_destination = instruction(0, "subs", "r3", "r2", "#4")
        result = self.decide(with_use, original, different_destination)
        self.assertEqual((result["rule"], result["affected"]), ("R-DEADREG", ["r3"]))
        with_use[4] = instruction(4, "mov", "r0", "r3")
        self.assertNotIn("rule", self.decide(with_use, original, different_destination))
        with_use[4] = instruction(4, "mov", "r0", "r2")
        zero = instruction(0, "cmp", "r2", "#0")
        identity = instruction(0, "subs", "r2", "#0")
        with_use[0] = zero
        self.assertEqual(self.decide(with_use, zero, identity)["rule"], "R-SAMEVAL")

    def test_byte_store_drops_only_unobserved_bits(self):
        original = instruction(0, "orr", "r2", "r2", "#1", size=4)
        change = instruction(0, "orr", "r2", "r2", "#257", size=4)
        body = instructions(original, instruction(4, "strb", "r2", "[r3]"), instruction(6, "bx", "lr"))
        self.assertEqual(self.decide(body, original, change)["rule"], "R-MOD")
        with_use = instructions(original, instruction(4, "strb", "r2", "[r3]"),
                                instruction(6, "mov", "r0", "r2"), instruction(8, "bx", "lr"))
        self.assertNotIn("rule", self.decide(with_use, original, change))
        body[4] = instruction(4, "strb", "r2", "[r2]")
        self.assertNotIn("rule", self.decide(body, original, change))

    def test_every_consumer_truncates_extension_difference(self):
        original = instruction(0, "uxth", "r3", "r3")
        change = instruction(0, "sxth", "r3", "r3")
        body = instructions(original, instruction(2, "strh", "r3", "[r0]"),
                            instruction(4, "strb", "r3", "[r1]"),
                            instruction(6, "mov", "r3", "#0"), instruction(8, "bx", "lr"))
        result = self.decide(body, original, change)
        self.assertEqual((result["rule"], result["consumers"]), ("R-MOD", [2, 4]))

    def test_extension_difference_must_not_escape_a_truncating_store(self):
        original = instruction(0, "uxth", "r3", "r3")
        change = instruction(0, "sxth", "r3", "r3")
        body = instructions(original, instruction(2, "strh", "r3", "[r0]"),
                            instruction(4, "mov", "r0", "r3"), instruction(6, "bx", "lr"))
        self.assertNotIn("rule", self.decide(body, original, change))
        body[2] = instruction(2, "strh", "r3", "[r3]")
        self.assertNotIn("rule", self.decide(body, original, change))

    def test_later_extension_can_discard_the_wider_difference(self):
        original = instruction(0, "uxth", "r3", "r3")
        change = instruction(0, "sxth", "r3", "r3")
        body = instructions(original, instruction(2, "strh", "r3", "[r0]"),
                            instruction(4, "uxth", "r3", "r3"),
                            instruction(6, "mov", "r0", "r3"), instruction(8, "bx", "lr"))
        self.assertEqual(self.decide(body, original, change)["rule"], "R-MOD")

    def test_register_shift_uses_only_the_low_count_byte(self):
        original = instruction(0, "and", "r1", "r1", "#15", size=4)
        change = instruction(0, "and", "r1", "r1", "#983055", size=4)
        body = instructions(original, instruction(4, "lsls", "r3", "r1"), instruction(6, "bx", "lr"))
        result = self.decide(body, original, change)
        self.assertEqual((result["rule"], result["observable_low_bits"]), ("R-MOD", 8))
        body[6] = instruction(6, "mov", "r0", "r1")
        body[8] = instruction(8, "bx", "lr")
        self.assertNotIn("rule", self.decide(body, original, change))

    def test_orr_with_all_ones_is_the_same_constant(self):
        original = instruction(0, "mov", "r3", "#4294967295", size=4)
        change = instruction(0, "orr", "r3", "r7", "#4294967295", size=4)
        body = instructions(original, instruction(4, "mov", "r0", "r3"), instruction(6, "bx", "lr"))
        self.assertEqual(self.decide(body, original, change)["rule"], "R-SAMEVAL")
        setting = instruction(0, "orrs", "r3", "r7", "#4294967295", size=4)
        self.assertNotIn("rule", self.decide(body, original, setting))

    def test_cbnz_fallthrough_makes_old_add_destination_zero(self):
        original = instruction(2, "mov", "r0", "r4")
        change = instruction(2, "add", "r0", "r4")
        body = instructions(instruction(0, "cbnz", "r0", "8"), original,
                            instruction(4, "bx", "lr"), instruction(8, "bx", "lr"))
        result = self.decide(body, original, change)
        self.assertEqual((result["rule"], result["path_fact"]), ("R-SAMEVAL", "r0=0"))

    def test_cbnz_fallthrough_zero_copy_may_be_preserved(self):
        original = instruction(8, "mov", "r4", "r0")
        change = instruction(8, "add", "r4", "r0")
        body = instructions(instruction(0, "mov", "r4", "r0"),
                            instruction(2, "cbnz", "r0", "12"), instruction(4, "nop"),
                            instruction(6, "nop"), original, instruction(10, "bx", "lr"),
                            instruction(12, "bx", "lr"))
        result = self.decide(body, original, change)
        self.assertEqual((result["rule"], result["preserved_zero_copy"]), ("R-SAMEVAL", 0))
        body[6] = instruction(6, "mov", "r4", "r1")
        self.assertNotIn("rule", self.decide(body, original, change))

    def test_equal_it_slot_makes_old_add_destination_zero(self):
        body = parse_listing(
            "   0: 2b00\tcmp r3, #0\n"
            "   2: bf08\tit eq\n"
            "   4: 463b\tmoveq r3, r7\n"
            "   6: 4618\tmov r0, r3\n"
            "   8: 4770\tbx lr\n"
        )
        original = body[4]
        change = replace(original, op="add")
        result = self.decide(body, original, change)
        self.assertEqual((result["rule"], result["path_fact"]), ("R-SAMEVAL", "r3=0"))
        body[0] = instruction(0, "cmp", "r2", "#0")
        self.assertNotIn("rule", self.decide(body, original, change))

    def test_equal_it_slot_needs_z_from_the_zero_compare(self):
        # An intervening flag write means EQ no longer implies r3 == 0 (coordinator fix, 2026-12-06).
        body = parse_listing(
            "   0: 2b00\tcmp r3, #0\n"
            "   2: 3101\tadds r1, #1\n"
            "   4: bf08\tit eq\n"
            "   6: 463b\tmoveq r3, r7\n"
            "   8: 4618\tmov r0, r3\n"
            "   a: 4770\tbx lr\n"
        )
        original = body[6]
        change = replace(original, op="add")
        self.assertNotIn("rule", self.decide(body, original, change))

    def test_cbz_implied_zero_makes_movs_adds_only_differ_in_dead_flags(self):
        original = instruction(4, "movs", "r0", "#2")
        change = instruction(4, "adds", "r0", "#2")
        body = instructions(instruction(0, "cbz", "r0", "4"), instruction(2, "bx", "lr"),
                            original, instruction(6, "cmp", "r1", "#0"),
                            instruction(8, "bx", "lr"))
        result = self.decide(body, original, change)
        self.assertEqual((result["rule"], result["path_fact"]), ("R-FLAGS", "r0=0"))
        body[6] = instruction(6, "b", "8", predicate="cs")
        self.assertEqual(self.decide(body, original, change)["reason"], "a changed flag is live")

    def test_zero_assignment_makes_mov_and_shift_data_equal(self):
        original = instruction(2, "mov", "r1", "r2")
        change = instruction(2, "lsls", "r1", "r2", "#24")
        body = instructions(instruction(0, "movs", "r2", "#0"), original,
                            instruction(4, "cmp", "r0", "#0"), instruction(6, "bx", "lr"))
        result = self.decide(body, original, change)
        self.assertEqual((result["rule"], result["zero_assignment"]), ("R-FLAGS", 0))
        body[0] = instruction(0, "movs", "r2", "#1")
        self.assertNotIn("rule", self.decide(body, original, change))

    def test_flag_setting_shift_observes_its_carry_bit(self):
        original = instruction(0, "orr", "r2", "r2", "#0", size=4)
        carry_change = instruction(0, "orr", "r2", "r2", "#2", size=4)
        body = instructions(original, instruction(4, "lsls", "r0", "r2", "#31"), instruction(6, "bx", "lr"))
        self.assertNotIn("rule", self.decide(body, original, carry_change))
        high_change = instruction(0, "orr", "r2", "r2", "#4", size=4)
        self.assertEqual(self.decide(body, original, high_change)["observable_low_bits"], 2)
        body[0] = instruction(0, "ldrb", "r2", "[r3]", size=4)
        signed = instruction(0, "ldrsb", "r2", "[r3]", size=4)
        self.assertEqual(self.decide(body, body[0], signed)["rule"], "R-MOD")

    def test_caller_saved_may_pass_through_a_call(self):
        original = instruction(0, "mov", "r2", "r1")
        mutation = instruction(0, "mov", "r3", "r1")
        caller = instructions(original, instruction(2, "bl", "100", size=4),
                              instruction(6, "mov", "r0", "r2"), instruction(8, "bx", "lr"))
        passing = summarize(instructions(instruction(0x100, "bx", "lr")), 0x100)
        replacing = summarize(instructions(instruction(0x100, "mov", "r2", "#0"),
                                           instruction(0x102, "bx", "lr")), 0x100)
        self.assertNotIn("r2", passing.writes)
        self.assertIn("r2", replacing.writes)
        flow = analyze(caller, 0, exits=AAPCS_RETURN | {"r0"}, callees={0x100: passing})
        self.assertNotIn("rule", mechanical_rule(flow, original, mutation))
        flow = analyze(caller, 0, exits=AAPCS_RETURN | {"r0"}, callees={0x100: replacing})
        self.assertEqual(mechanical_rule(flow, original, mutation)["rule"], "R-DEADREG")

    def test_unknown_call_keeps_registers_and_flags_live(self):
        original = instruction(0, "mov", "r2", "r1")
        caller = instructions(original, instruction(2, "bl", "100", size=4), instruction(6, "bx", "lr"))
        for mutation in (instruction(0, "mov", "r3", "r1"), instruction(0, "movs", "r2", "r1")):
            self.assertNotIn("rule", self.decide(caller, original, mutation))

    def test_call_follows_carry_into_the_callee(self):
        original = instruction(0, "add", "r1", "r2", "#1", size=4)
        mutant = instruction(0, "adds", "r1", "r2", "#1", size=4)
        caller = instructions(original, instruction(4, "bl", "100", size=4), instruction(8, "bx", "lr"))
        read_carry = instruction(0x102, "adc", "r0", "r0", "r2", size=4)
        before = summarize(instructions(instruction(0x100, "nop"), read_carry, instruction(0x106, "bx", "lr")),
                           0x100)
        after = summarize(instructions(instruction(0x100, "cmp", "r0", "#0"), read_carry,
                                       instruction(0x106, "bx", "lr")), 0x100)
        flow = analyze(caller, 0, exits=AAPCS_RETURN | {"r0"}, callees={0x100: before})
        self.assertEqual(mechanical_rule(flow, original, mutant)["reason"], "a changed flag is live")
        flow = analyze(caller, 0, exits=AAPCS_RETURN | {"r0"}, callees={0x100: after})
        self.assertEqual(mechanical_rule(flow, original, mutant)["rule"], "R-FLAGS")

    def test_padding_after_return(self):
        slot = instruction(2, "nop")
        body = instructions(instruction(0, "bx", "lr"), slot)
        self.assertEqual(self.decide(body, slot, None)["rule"], "R-PAD")
        self.assertNotIn("rule", mechanical_rule(analyze(body, 0, entries=(2,)), slot, None))

    def test_reachable_padding_rejects(self):
        slot = instruction(2, "nop")
        body = instructions(instruction(0, "b", "2"), slot, instruction(4, "bx", "lr"))
        self.assertNotIn("rule", self.decide(body, slot, None))

    def test_a_literal_read_of_padding_rejects(self):
        slot = instruction(4, "nop")
        body = instructions(instruction(0, "ldr", "r0", "[pc, #0]", literal=4),
                            instruction(2, "bx", "lr"), slot)
        self.assertNotIn("rule", self.decide(body, slot, None))

    def test_unresolved_transfer_cannot_prove_padding(self):
        slot = instruction(2, "nop")
        body = instructions(instruction(0, "bx", "r3"), slot)
        self.assertNotIn("rule", self.decide(body, slot, None))

    def test_table_and_indirect_call_stops_keep_live_state_until_proved(self):
        original = instruction(0, "mov", "r2", "r1")
        mutant = instruction(0, "movs", "r2", "r1")
        after = instruction(4, "pop", "{pc}")
        for transfer, facts in (
            (instruction(2, "blx", "r3"), {}),
            (instruction(2, "blx", "r3"), {"indirect": {2: 0x100}}),
            (instruction(2, "tbb", "[pc, r0]"), {}),
            (instruction(2, "tbh", "[pc, r0, lsl #1]"), {"tables": {2: TableBranch(4, 2, (0x100,))}}),
        ):
            with self.subTest(transfer=transfer.op, facts=facts):
                flow = analyze(instructions(original, transfer, after), 0, **facts)
                self.assertEqual(flow.unresolved_transfers, {2})
                self.assertNotIn("rule", mechanical_rule(flow, original, mutant))
        leaves_flags_unchanged = summarize(instructions(instruction(0x100, "bx", "lr")), 0x100)
        indirect = instruction(2, "blx", "r3")
        flow = analyze(instructions(original, indirect, after), 0,
                       callees={0x100: leaves_flags_unchanged}, indirect={2: 0x100})
        self.assertFalse(flow.unresolved_transfers)
        self.assertEqual(mechanical_rule(flow, original, mutant)["rule"], "R-FLAGS")

    def test_bounded_table_can_reach_padding(self):
        slot = instruction(8, "nop")
        body = instructions(instruction(0, "tbb", "[pc, r0]", size=4), slot,
                            instruction(10, "bx", "lr"))
        jumps_to_slot = {0: TableBranch(4, 1, (8,))}
        jumps_past_slot = {0: TableBranch(4, 1, (10,))}
        self.assertNotIn("rule", mechanical_rule(analyze(body, 0, tables=jumps_to_slot), slot, None))
        self.assertEqual(mechanical_rule(analyze(body, 0, tables=jumps_past_slot), slot, None)["rule"], "R-PAD")

    @unittest.skipUnless(find_spec("elftools") and shutil.which("arm-none-eabi-gcc")
                         and shutil.which("arm-none-eabi-objdump"), "the linked regression needs Arm GNU tools and pyelftools")
    def test_table_branch_base_can_be_halfword_aligned(self):
        from oracle.armv8m.thumb_image import Image

        source = """
.syntax unified
.thumb
.section .vectors,"a",%progbits
.word 0x20001000
.word test_tbb
.text
.macro make_table name, branch, entry
  .balign 4
  .global \\name
  .type \\name, %function
  .thumb_func
\\name:
  nop
  cmp r0, #1
  bhi 3f
  .ifc \\branch,tbb
    tbb [pc, r0]
  .else
    tbh [pc, r0, lsl #1]
  .endif
1:
  .\\entry (2f-1b)/2, (3f-1b)/2
2:
  movs r0, #5
  bx lr
3:
  movs r0, #7
  bx lr
  .size \\name, .-\\name
.endm
make_table test_tbb, tbb, byte
make_table test_tbh, tbh, hword
"""
        with tempfile.TemporaryDirectory() as temp:
            assembly = Path(temp) / "table.s"
            executable = assembly.with_suffix(".out")
            assembly.write_text(source)
            subprocess.run(["arm-none-eabi-gcc", "-march=armv8-m.main", "-mthumb", "-nostdlib", "-Ttext=0x10000",
                            "-Wl,--section-start=.vectors=0", "-Wl,-e,test_tbb", assembly, "-o", executable], check=True)
            image = Image(executable)
        for op, table_size in (("tbb", 2), ("tbh", 4)):
            with self.subTest(op=op):
                fn = image.function(f"test_{op}")
                site = fn.pc + 6
                table = site + 4
                actual = image.table_branches(fn)
                self.assertEqual(actual, {site: TableBranch(table, table_size, (table + table_size, table + table_size + 4))})
                self.assertFalse(image.flow(fn).unresolved_transfers)
                image.roots.add(site)
                self.assertFalse(image.table_branches(fn))
                image.roots.remove(site)

    def test_branch_targets_must_converge_without_observable_work(self):
        original = instruction(0, "b", "4", predicate="eq")
        mutant = instruction(0, "b", "8", predicate="eq")
        body = instructions(original, instruction(2, "mov", "r0", "#0"),
                            instruction(4, "b", "a"), instruction(8, "nop"), instruction(10, "bx", "lr"))
        evidence = self.decide(body, original, mutant)
        self.assertEqual(evidence["retail_branch_path"], (4, 10))
        self.assertEqual(evidence["mutation_branch_path"], (8, 10))
        body[8] = instruction(8, "mov", "r0", "#1")
        self.assertNotIn("rule", self.decide(body, original, mutant))
        body[8] = instruction(8, "b", "0")
        self.assertNotIn("rule", self.decide(body, original, mutant))

    def test_signed_and_unsigned_branches_need_bounded_inputs(self):
        original = instruction(6, "b", "a", predicate="hi")
        mutant = instruction(6, "b", "a", predicate="gt")
        body = instructions(instruction(0, "nop"), instruction(2, "ldrb", "r2", "[r0]"),
                            instruction(4, "cmp", "r2", "#10"), original,
                            instruction(8, "movs", "r0", "#0"), instruction(10, "bx", "lr"))
        result = self.decide(body, original, mutant)
        self.assertEqual(result["rule"], "R-RANGE")
        self.assertEqual(result["unsigned_upper_bounds"], [255, 10])
        body[0] = instruction(0, "cbz", "r0", "4")
        self.assertNotIn("rule", self.decide(body, original, mutant))
        body[0] = instruction(0, "nop")
        body[2] = instruction(2, "ldr", "r2", "[r0]")
        self.assertNotIn("rule", self.decide(body, original, mutant))
        body[2] = instruction(2, "ldrb", "r2", "[r0]")
        body[8] = instruction(8, "bx", "r3")
        self.assertNotIn("rule", self.decide(body, original, mutant))

    def test_increment_by_one_gives_identical_zero_and_carry_predicates(self):
        original = instruction(2, "it", "eq")
        mutant = instruction(2, "it", "cs")
        body = instructions(instruction(0, "adds", "r3", "r0", "#1"), original,
                            instruction(4, "mov", "r0", "#0", predicate="eq"), instruction(6, "bx", "lr"))
        self.assertEqual(self.decide(body, original, mutant)["rule"], "R-SAMEVAL")
        body[0] = instruction(0, "adds", "r3", "r0", "#2")
        self.assertNotIn("rule", self.decide(body, original, mutant))

    def test_final_it_slot_with_dead_flags(self):
        original = Instruction(2, 4, "mov", ("r0", "r1"), "eq", it_start=0, last_in_it=True)
        mutant = Instruction(2, 4, "movs", ("r0", "r1"), "eq", it_start=0, last_in_it=True)
        body = instructions(instruction(0, "it", "eq"), original, instruction(6, "bx", "lr"))
        self.assertEqual(self.decide(body, original, mutant)["rule"], "R-FLAGS")
        outside = instruction(2, "movs", "r0", "r1", size=4)
        self.assertNotIn("rule", self.decide(body, original, outside))

    def test_return_variants_need_their_own_evidence(self):
        original = instruction(0, "bx", "lr")
        bxns = instruction(0, "bxns", "lr")
        blx = instruction(0, "blx", "lr")
        observed = ReturnProof((0x100,), (0x200,), True)
        body = instructions(original)
        self.assertNotIn("rule", self.decide(body, original, bxns, ordinary=observed))
        self.assertEqual(self.decide(body, original, bxns, secure_only=True, ordinary=observed)["rule"], "R-BXNS")
        self.assertNotIn("rule", self.decide(body, original, blx, secure_only=True, ordinary=observed))
        self.assertEqual(self.decide(body, original, blx, secure_only=True, dead_lr=observed)["rule"], "R-BLXLR")
        self.assertNotIn("rule", self.decide(body, original, blx, secure_only=True,
                                           dead_lr=ReturnProof((0x100,), (0x200,), False)))

    def test_conditional_objdump_operands(self):
        result = parse_listing("""
   0:  bf0c       \tite\teq
   2:  2101       \tmoveq\tr1, #1
   4:  2102       \tmovne\tr1, #2
   6:  4901       \tldr\tr1, [pc, #4]\t@ (c <example+0xc>)
   8:  4770       \tbx\tlr
""")
        self.assertEqual((result[2].op, result[2].predicate), ("mov", "eq"))
        self.assertEqual((result[4].op, result[4].predicate), ("mov", "ne"))
        self.assertFalse(result[2].last_in_it)
        self.assertTrue(result[4].last_in_it)
        self.assertEqual(result[6].operands, ("r1", "[pc, #4]"))
        self.assertEqual(result[6].literal, 12)

    def test_s_suffixes_only_change_predicate_inside_it(self):
        result = parse_listing("""
   0:  2201       \tmovs\tr2, #1
   2:  3a01       \tsubs\tr2, #1
   4:  439a       \tbics\tr2, r3
   6:  bf68       \tit\tvs
   8:  2200       \tmovvs\tr2, #0
   a:  4610       \tmov\tr0, r2
   c:  4770       \tbx\tlr
""")
        self.assertEqual([(result[pc].op, result[pc].predicate) for pc in (0, 2, 4, 8)],
                         [("movs", ""), ("subs", ""), ("bics", ""), ("mov", "vs")])
        flow = analyze(result, 0, exits=AAPCS_RETURN | {"r0"})
        self.assertIn("r2", flow.live_in[8])
        self.assertNotIn("r2", flow.live_in[0])

    @unittest.skipUnless(find_spec("elftools") and shutil.which("arm-none-eabi-gcc")
                         and shutil.which("arm-none-eabi-objdump"), "the tail regression needs Arm GNU tools and pyelftools")
    def test_tail_returns_follow_callers_and_apply_each_linked_object_boundary(self):
        from oracle.armv8m.thumb_image import Image

        preamble = """
.syntax unified
.thumb
.text
.macro begin name
  .global \\name
  .type \\name, %function
  .thumb_func
\\name:
.endm
.macro end name
  .size \\name, . - \\name
.endm
"""
        caller = """
.section .vectors,"a",%progbits
.word 0x20001000
.word boot
.text
begin boot
  push {r4, lr}
  bl same_outer
  str r0, [r4]
  str r2, [r4, #4]
  str r3, [r4, #8]
  str.w r12, [r4, #12]
  bl cross_outer
  str r0, [r4]
  str r2, [r4, #4]
  str r3, [r4, #8]
  str.w r12, [r4, #12]
  bl reset_lr
  pop {r4, pc}
end boot
begin reset_lr
  bx lr
end reset_lr
begin same_outer
  b same_inner
end same_outer
begin same_inner
  b same_leaf
end same_inner
begin same_leaf
  bx lr
end same_leaf
begin cross_outer
  b other_object
end cross_outer
begin cross_leaf
  bx lr
end cross_leaf
.section .debug_loc,"",%progbits
.space 0x10002
"""
        bridge = """
begin other_object
  b cross_leaf
end other_object
.section .debug_loc,"",%progbits
.space 0x100
"""
        with tempfile.TemporaryDirectory() as temp:
            main, other, executable, link_map = (Path(temp) / name for name in ("main.s", "other.s", "out", "out.map"))
            main.write_text(preamble + caller)
            other.write_text(preamble + bridge)
            subprocess.run(["arm-none-eabi-gcc", "-march=armv8-m.main", "-mthumb", "-nostdlib", "-Ttext=0x10000",
                            "-Wl,--section-start=.vectors=0", "-Wl,-e,boot", f"-Wl,-Map,{link_map}", main, other,
                            "-o", executable], check=True)
            precise = Image(executable, link_map=link_map)
            conservative = Image(executable)

        same = precise.function("same_leaf")
        across = precise.function("cross_leaf")
        self.assertEqual(precise.input_objects[across.pc], precise.input_objects[precise.function("boot").pc])
        self.assertNotEqual(precise.input_objects[across.pc], precise.input_objects[precise.function("other_object").pc])
        scratch = {"r2", "r3", "r12"}
        self.assertTrue(scratch | {"r0"} <= precise.observed_on_return(same))
        self.assertTrue(precise.ordinary_entry(same, dead_lr=True))
        self.assertTrue(precise.ordinary_entry(across, dead_lr=True))
        self.assertIn("r0", precise.observed_on_return(across))
        self.assertFalse(scratch & precise.observed_on_return(across))
        self.assertTrue(scratch <= conservative.observed_on_return(conservative.function("cross_leaf")))

    @unittest.skipUnless(find_spec("elftools") and shutil.which("arm-none-eabi-gcc")
                         and shutil.which("arm-none-eabi-objdump"), "the linked regression needs Arm GNU tools and pyelftools")
    def test_linked_caller_liveness_and_pointer_sources(self):
        from oracle.armv8m.thumb_image import Image

        source = """
.syntax unified
.thumb
.section .vectors,"a",%progbits
.word 0x20001000
.word boot
.word exception_leaf
.text
.macro begin name
  .global \\name
  .type \\name, %function
  .thumb_func
\\name:
.endm
.macro end name
  .size \\name, . - \\name
.endm
begin boot
  bl dead_caller
  movs r0, #0
  bl live_caller
  bl forwarder
  bl table_caller
1: b 1b
end boot
begin dead_caller
  push {r4, lr}
  bl dead_leaf
  pop {r4, pc}
end dead_caller
begin live_caller
  push {r4, lr}
  bl live_leaf
  adc.w r0, r0, r2
  mov r1, lr
  pop {r4, pc}
end live_caller
begin dead_leaf
  bx lr
end dead_leaf
begin live_leaf
  bx lr
end live_leaf
begin exception_leaf
  bx lr
end exception_leaf
begin forwarder
  ldr r0, =forwarded_leaf
  b dispatcher
end forwarder
begin dispatcher
  push {r4, lr}
  mov r4, r0
  bl keeper
  blx r4
  pop {r4, pc}
end dispatcher
begin keeper
  mrs r0, primask
  bx lr
end keeper
begin table_caller
  push {r4, lr}
  ldr r3, =slot
  ldr r3, [r3]
  blx r3
  pop {r4, pc}
end table_caller
begin table_caller_after_callback
  push {r4, lr}
  ldr r4, =slot
  blx r2
  ldr r3, [r4]
  blx r3
  pop {r4, pc}
end table_caller_after_callback
begin readonly_caller
  push {r4, lr}
  ldr r2, =read_slot
  ldr r3, [r2, #4]
  mov r4, r3
  blx r4
  pop {r4, pc}
end readonly_caller
begin bypass_caller
  push {r4, lr}
  ldr r2, =read_slot
  cbz r0, 1f
  ldr r3, [r2, #4]
1: blx r3
  pop {r4, pc}
end bypass_caller
begin indirect_jump
  ldr r3, =forwarded_leaf
  ldr.w pc, [r2]
  blx r3
  bx lr
end indirect_jump
begin forwarded_leaf
  bx lr
end forwarded_leaf
begin initialized_leaf
  bx lr
end initialized_leaf
.ltorg
.section .rodata,"a",%progbits
.balign 4
read_slot:
  .word 0
  .word forwarded_leaf
.data
.balign 4
slot:
  .word initialized_leaf
"""
        with tempfile.TemporaryDirectory() as temp:
            assembly = Path(temp) / "calls.s"
            executable = assembly.with_suffix(".out")
            assembly.write_text(source)
            subprocess.run(["arm-none-eabi-gcc", "-march=armv8-m.main", "-mthumb", "-nostdlib", "-Ttext=0x10000",
                            "-Wl,--section-start=.vectors=0", "-Wl,-e,boot", assembly, "-o", executable], check=True)
            image = Image(executable)
        self.assertTrue(image.ordinary_entry(image.function("dead_leaf"), dead_lr=True))
        self.assertTrue(image.ordinary_entry(image.function("live_leaf")))
        self.assertFalse(image.ordinary_entry(image.function("live_leaf"), dead_lr=True))
        self.assertFalse(image.ordinary_entry(image.function("exception_leaf")))
        self.assertNotIn("r0", image.observed_on_return(image.function("dead_leaf")))
        self.assertTrue({"r0", "r2", "C"} <= image.observed_on_return(image.function("live_leaf")))
        forwarded = image.indirect_entries(image.function("forwarded_leaf"))
        self.assertTrue(all(not row["writable_initializer"] for row in forwarded))
        self.assertEqual({image.owner(row["transfer"]).names for row in forwarded},
                         {("bypass_caller",), ("dispatcher",), ("readonly_caller",)})
        self.assertEqual(image.immutable_targets(image.function("readonly_caller")),
                         {image.function("forwarded_leaf").pc})
        self.assertFalse(image.immutable_targets(image.function("bypass_caller")))
        self.assertFalse(image.immutable_targets(image.function("table_caller")))
        initializers = {image.owner(row["transfer"]).names[0]: row
                        for row in image.indirect_entries(image.function("initialized_leaf"))}
        self.assertEqual(set(initializers), {"table_caller", "table_caller_after_callback"})
        self.assertTrue(all(row["writable_initializer"] and len(row["pointer_words"]) == 2
                            for row in initializers.values()))
        self.assertFalse(initializers["table_caller"]["assumed_preserved_at"])
        self.assertEqual(len(initializers["table_caller_after_callback"]["assumed_preserved_at"]), 1)
        self.assertFalse(image.ordinary_entry(image.function("initialized_leaf")))

    @unittest.skipUnless(find_spec("unicorn") and find_spec("elftools"), "the stack fixture test needs Unicorn and pyelftools")
    def test_stack_input_and_output_share_the_same_word(self):
        from oracle.armv8m.engine import CODE, STUB_OFFSET, execute
        from oracle.armv8m.pilot import thumb_branch
        from oracle.armv8m.spec import Call, PAGE

        before, after = 0x12456789, 0xfed321cb
        # Put the input on the stack, call its updater and return the resulting word.
        body = bytes.fromhex("10b5 82b0 0090 6846") + thumb_branch(CODE + 8, CODE + STUB_OFFSET, link=True)
        body += bytes.fromhex("0098 02b0 10bd")
        update = Call("update_word", ("word",), stack_input=(0, 4), stack_output=(0, 4))
        observed, _ = execute(body, bytes(PAGE), (before,), 0x25, calls=(update,),
                              call_outputs=(("update_word", after.to_bytes(4, "little")),))
        self.assertEqual(observed.result, after)
        self.assertEqual(observed.calls, ((0, "update_word", (before.to_bytes(4, "little"),)),))

    @unittest.skipUnless(find_spec("unicorn"), "the callee-residue test needs Unicorn")
    def test_call_fixture_can_model_linked_scratch_register_residue(self):
        from oracle.armv8m.engine import CODE, STUB_OFFSET, execute
        from oracle.armv8m.pilot import thumb_branch
        from oracle.armv8m.spec import Call, PAGE

        # Save LR while preserving the public 8-byte stack alignment, call the
        # stub, and return its modeled r3 residue through r0.
        body = bytes.fromhex("10b5") + thumb_branch(CODE + 2, CODE + STUB_OFFSET, link=True)
        body += bytes.fromhex("184610bd")
        call = Call("linked_callee", ())
        observed, _ = execute(body, bytes(PAGE), (), 0x25, calls=(call,),
                              call_registers=(("linked_callee", ((3, 1),)),))
        self.assertEqual(observed.result, 1)
        with self.assertRaisesRegex(ValueError, "outside caller-scratch"):
            execute(body, bytes(PAGE), (), 0x25, calls=(call,),
                    call_registers=(("linked_callee", ((5, 1),)),))

    @unittest.skipUnless(find_spec("unicorn"), "the encoding execution regression needs Unicorn")
    def test_thumb_gate_rejects_bx_before_final_it_slot(self):
        from struct import pack
        from oracle.armv8m.engine import execute
        from oracle.armv8m.spec import PAGE

        for value in (0, 1):
            with self.subTest(value=value):
                # CMP r0,#0; IT EQ; BXEQ LR; NOP; BX LR.
                execute(pack("<5H", 0x2800, 0xbf08, 0x4770, 0xbf00, 0x4770), bytes(PAGE), (value,), 0x25)
                with self.assertRaisesRegex(ValueError, "UNPREDICTABLE Thumb BX"):
                    execute(pack("<5H", 0x2800, 0xbf04, 0x4770, 0xbf00, 0x4770), bytes(PAGE), (value,), 0x25)


if __name__ == "__main__":
    unittest.main()
