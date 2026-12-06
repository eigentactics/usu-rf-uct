# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Report mechanically established rules for surviving Thumb substitutions."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import tempfile

from .thumb_flow import (AAPCS_RETURN, FLAG_FORMS, GENERAL, OPAQUE, SAFE_DESTINATION,
                         Effect, analyze, changed_flags, opcode, parse_listing, register, registers)


@dataclass(frozen=True)
class ReturnProof:
    retail_calls: tuple[int, ...] = ()
    replacement_calls: tuple[int, ...] = ()
    retail_lr_ordinary: bool = False

    @property
    def complete(self):
        return bool(self.retail_calls and self.replacement_calls and self.retail_lr_ordinary)


def mechanical_rule(flow, original, mutant, *, secure_only=False, ordinary=ReturnProof(),
                    dead_lr=ReturnProof(), immutable_thumb=None):
    """Return a proposed classification with the concrete proof conditions."""
    site = original.pc
    if (original.op == "nop" and site not in flow.reachable and not flow.unknown_flow
            and not flow.unknown_entry
            and not any(pc in flow.touched_data for pc in range(site, original.next))):
        return {"rule": "R-PAD", "classification": "unreachable", "reachable_instructions": len(flow.reachable),
                "literal_reference": False}
    if (mutant is None or mutant.size != original.size or original.pc not in flow.reachable
            or original.predicate != mutant.predicate or (original.predicate and not original.last_in_it)):
        return {"reason": "unsupported encoding, IT slot, or an unproved entry path"}
    if (not original.predicate and original.op in {"bx", "blx"}
            and mutant.op == original.op + "ns" and mutant.operands == original.operands):
        if secure_only and original.operands == ("lr",) and ordinary.complete:
            return {"rule": "R-BXNS", "classification": "equivalent", "secure_only": True,
                    "retail_call_sites": ordinary.retail_calls, "replacement_call_sites": ordinary.replacement_calls}
        if secure_only and immutable_thumb is not None:
            return {"rule": "R-BXNS", "classification": "equivalent", "secure_only": True,
                    "immutable_thumb_target": immutable_thumb}
        return {"reason": "the Secure state or normal Thumb transfer target is unproved"}
    if (not original.predicate and original.op == "bx" and mutant.op == "blx"
            and original.operands == mutant.operands == ("lr",)):
        if secure_only and dead_lr.complete:
            return {"rule": "R-BLXLR", "classification": "equivalent", "secure_only": True,
                    "retail_call_sites": dead_lr.retail_calls, "replacement_call_sites": dead_lr.replacement_calls}
        return {"reason": "ordinary LR or dead LR at every linked caller is unproved"}

    old_op, old_sets = opcode(original)
    new_op, new_sets = opcode(mutant)
    old_inputs = registers(",".join(original.operands))
    new_inputs = registers(",".join(mutant.operands))
    if (
        old_op != new_op or old_op not in FLAG_FORMS | SAFE_DESTINATION
        or not (old_inputs | new_inputs) <= GENERAL
    ):
        return {"reason": "the substitution is outside the modeled register and flag forms"}
    live = flow.live_out[site]
    measured = {"successors": flow.successors[site], "live_after": sorted(live)}
    if old_sets != new_sets and original.operands == mutant.operands:
        affected = changed_flags(original) | changed_flags(mutant)
        measured["affected"] = sorted(affected)
        if not affected & live:
            return {**measured, "rule": "R-FLAGS", "classification": "equivalent"}
        return {**measured, "reason": "a changed flag is live"}

    if (old_op in SAFE_DESTINATION and old_sets == new_sets and original.operands and mutant.operands
            and original.operands[1:] == mutant.operands[1:]):
        old_destination = register(original.operands[0])
        new_destination = register(mutant.operands[0])
        if old_destination in GENERAL and new_destination in GENERAL and old_destination != new_destination:
            # Flag-setting two-operand ALU forms can use the destination as an input.
            if old_sets and len(original.operands) == 2 and old_op not in {"mov", "mvn"}:
                return {**measured, "reason": "the changed destination can change a live data operand or flags"}
            affected = {old_destination, new_destination}
            measured["affected"] = sorted(affected)
            if not affected & live:
                return {**measured, "rule": "R-DEADREG", "classification": "equivalent"}
            return {**measured, "reason": "a changed register is live"}
    return {**measured, "reason": "the modeled flag and destination proofs do not apply"}


def decode_mutation(retail, body, instruction, offset, bit, temporary):
    from .engine import thumb_it_end, thumb_it_slots, validate_thumb32

    start = instruction.pc if instruction.it_start is None else instruction.it_start
    size = min(instruction.pc + 18, body.pc + body.size) - start
    data = retail.bytes_at(start, size)
    if data is None or not 0 <= offset - start < len(data) or not 0 <= bit < 8:
        return None, None
    mutation = bytearray(data)
    mutation[offset - start] ^= 1 << bit
    temporary.write_bytes(mutation)
    disassembly = subprocess.check_output(
        ["arm-none-eabi-objdump", "-D", "-b", "binary", "-m", "arm", "-M", "force-thumb,reg-names-std",
         f"--adjust-vma={start}", temporary], text=True)
    decoded = parse_listing(disassembly).get(instruction.pc)
    index = instruction.pc - start
    try:
        if decoded and decoded.size == 4:
            validate_thumb32(int.from_bytes(mutation[index:index + 2], "little"),
                             int.from_bytes(mutation[index + 2:index + 4], "little"))
        for head in {0, index}:
            if slots := thumb_it_slots(int.from_bytes(mutation[head:head + 2], "little")):
                thumb_it_end(mutation, head, slots)
    except ValueError as error:
        return decoded, str(error)
    return decoded, None


def combined_callees(retail, replacement, function):
    result = {}
    for address in retail.branch_targets(function):
        definition = retail.functions.get(address)
        if definition is None:
            continue
        matches = set().union(*(replacement.symbols.get(name, set()) for name in definition.names))
        if len(matches) != 1:
            continue
        baseline, candidate = retail.summary(address), replacement.summary(next(iter(matches)))
        result[address] = Effect(baseline.reads | candidate.reads, baseline.writes & candidate.writes)
    return result


def review_body(pinned, retail, replacement, symbol, positions, *, secure_only):
    from .accessors import ACCESSORS
    from .objects import DRIVER, read_member
    from .pilot import bind, code_for

    spec = ACCESSORS[symbol]
    function = retail.function(symbol)
    other = replacement.function(symbol)
    start = function.pc
    archive_body, relocations = code_for(read_member(pinned[DRIVER], spec.member), symbol)
    targets = {}
    for offset, kind, name in relocations:
        if kind == 2:
            # Read the literal already resolved in the linked image. Its
            # address and data effects are checked by the linked analysis.
            literal = retail.bytes_at(start + offset, 4)
            if literal is None:
                raise ValueError(f"missing linked literal for {symbol} to {name}")
            targets[name] = int.from_bytes(literal, "little")
        else:
            targets[name] = retail.symbol_address(name)
    body_bytes = retail.bytes_at(start, function.size)
    if body_bytes != bind(archive_body, relocations, start, targets):
        raise ValueError(f"linked control body does not match the pinned archive for {symbol}")

    body = retail.body(function)
    exits = (AAPCS_RETURN | {f"r{i}" for i in range(spec.result_words)}
             | retail.observed_on_return(function) | replacement.observed_on_return(other))
    indirect = retail.indirect_calls(function)
    other_entries = retail.alternate_entries(function)
    flow = analyze(body, start, exits=exits, callees=combined_callees(retail, replacement, function),
                   indirect=indirect, entries=other_entries, tables=retail.table_branches(function))
    ordinary_calls = retail.ordinary_entry(function) if secure_only else ()
    replacement_calls = replacement.ordinary_entry(other) if ordinary_calls else ()
    dead_calls = retail.ordinary_entry(function, dead_lr=True) if ordinary_calls else ()
    replacement_dead_calls = replacement.ordinary_entry(other, dead_lr=True) if dead_calls else ()
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        temporary = Path(folder) / "mutated-thumb.bin"
        for position in positions:
            byte, bit = position["byte_offset"], position["bit"]
            if not 0 <= byte < len(archive_body) or not 0 <= bit < 8:
                raise ValueError(f"mutation position lies outside {symbol}")
            address = start + byte
            instruction = body.get(address & ~1)
            if instruction is None and address >= start + 2:
                instruction = body.get((address & ~1) - 2)
            if instruction is None or address >= instruction.next or instruction.op.startswith("."):
                rows.append({**position, "reason": "the changed byte lies in literal data or undecoded bytes"})
                continue
            pc = instruction.pc
            mutant, invalid = decode_mutation(retail, function, instruction, address, bit, temporary)
            normal = bool(instruction.op == "bx" and instruction.operands == ("lr",)
                          and ordinary_calls and retail.normal_lr_at(function, pc))
            target = indirect.get(pc)
            if target is not None:
                if not any(name in replacement.symbols for name in retail.functions[target].names):
                    target = None
            result = mechanical_rule(
                flow, instruction, mutant if not invalid else None, secure_only=secure_only,
                ordinary=ReturnProof(ordinary_calls, replacement_calls, normal),
                dead_lr=ReturnProof(dead_calls, replacement_dead_calls, normal), immutable_thumb=target)
            if invalid and pc in flow.reachable:
                result = {"classification": "invalid_encoding", "reason": invalid}
            decoded = (None if mutant is None else
                       {"operation": mutant.op, "operands": mutant.operands, "predicate": mutant.predicate})
            rows.append({**position, "instruction_offset": pc - start,
                         "retail": {"operation": instruction.op, "operands": instruction.operands,
                                    "predicate": instruction.predicate},
                         "mutation": decoded, **result})
    return {"body": symbol, "retail_start": start, "replacement_start": other.pc,
            "alternate_entries": other_entries, "unknown_control_flow": flow.unknown_flow,
            "retail_indirect_entries": retail.indirect_entries(function),
            "replacement_indirect_entries": replacement.indirect_entries(other),
            "observed_on_return": sorted(exits), "positions": rows}


def main():
    from .accessors import ACCESSORS
    from .objects import archives
    from .thumb_image import Image

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--retail", required=True, type=Path)
    parser.add_argument("--replacement", required=True, type=Path)
    parser.add_argument("--survivors-dir", required=True, type=Path)
    parser.add_argument("--secure-only", action="store_true", help="use the reviewed Secure-only configuration")
    parser.add_argument("symbols", nargs="*")
    args = parser.parse_args()
    pinned = archives(args.sdk)
    retail, replacement = Image(args.retail), Image(args.replacement)
    symbols = args.symbols or sorted(path.stem for path in args.survivors_dir.glob("*.json"))
    if not symbols:
        parser.error("no survivor lists were selected")
    unknown = set(symbols) - set(ACCESSORS)
    if unknown:
        parser.error("no accessor records for " + ", ".join(sorted(unknown)))
    reports = {}
    for symbol in symbols:
        positions = json.loads((args.survivors_dir / f"{symbol}.json").read_text())
        reports[symbol] = review_body(pinned, retail, replacement, symbol, positions, secure_only=args.secure_only)
    print(json.dumps({"retail_sha256": retail.sha256, "replacement_sha256": replacement.sha256,
                      "secure_only": args.secure_only, "subjects": reports}, indent=2))


if __name__ == "__main__":
    main()
