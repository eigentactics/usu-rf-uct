# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Positive and mutation controls for btslots.py on synthetic listings (no retail bytes).

Each case is a hand-written function in objdump's text form; the expected events are listed.
Mutations change one instruction and must change the result in the stated way."""
import re
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # siblings under python3 -I
import btslots as B


def lst(text):
    ins = []
    for line in text.strip().splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(\S+)\s*(.*?)\s*$", line)
        ops = m.group(3)
        ins.append([int(m.group(1), 16), m.group(2), [B.norm(o.strip()) for o in ops.split(",")] if ops else [], []])
    return ins


def run(text, lo12=False, jt=None):
    ev = []
    st = B.run_stream("f", lst(text), {lst(text)[0][0]: "f"}, ev, "rom", lo12=lo12, jt=jt)
    return ev, st


def calls(ev):
    return sorted((e["table"], e["slot"]) for e in ev if e["kind"] == "CALL")


def nz(ev, reg="a0"):
    return [e["args"][reg]["nz"] for e in ev if e["kind"] == "CALL"]


CASES = []


def case(name):
    def d(f):
        CASES.append((name, f))
        return f
    return d


@case("constant seed: lui + lw -120 + slot load + jalr")
def _():
    ev, _ = run("""
    100: lui a5,0x3fce0
    104: lw a5,-120(a5)
    108: lw a4,8(a5)
    10c: jalr a4
    10e: ret""")
    assert calls(ev) == [("modules", 8)], calls(ev)


@case("spilled address-of (review 56 injection shape), then pointer load and slot 92")
def _():
    ev, _ = run("""
    100: addi sp,sp,-32
    102: lui s11,0x3fce0
    106: addi s11,s11,-116
    10a: sw s11,4(sp)
    10c: li s11,0
    10e: lw a4,4(sp)
    110: lw a4,0(a4)
    112: lw a3,92(a4)
    114: jalr a3
    116: addi sp,sp,32
    118: ret""")
    assert calls(ev) == [("ip", 92)], calls(ev)


@case("table pointer + constant rebase, tail call through the slot")
def _():
    ev, _ = run("""
    100: lui s0,0x3fce0
    104: lw a5,-116(s0)
    108: addi a5,a5,512
    10c: lw a5,8(a5)
    10e: jr a5""")
    assert calls(ev) == [("ip", 520)], calls(ev)
    assert [e["tail"] for e in ev if e["kind"] == "CALL"] == [True]


@case("pointer loaded before a switch jump: the case body is reached through the all-edges rule")
def _():
    ev, _ = run("""
    100: lui s3,0x3fce0
    104: lw s2,-128(s3)
    108: lw a5,0(a0)
    10a: jr a5
    10c: lw a4,40(s2)
    10e: jalr a4
    110: ret""")
    assert calls(ev) == [("plf", 40)], calls(ev)


@case("switch with known jump-table words: the case target gets the dispatch state; an empty set is a tail call")
def _():
    src = """
    100: lui s3,0x3fce0
    104: lw s2,-128(s3)
    108: lw a5,0(a0)
    10a: jr a5
    10c: li a0,1
    10e: lw a4,40(s2)
    110: jalr a4
    112: ret"""
    ev, _ = run(src, jt={0x10e})
    assert calls(ev) == [("plf", 40)], calls(ev)
    ev, st = run(src, jt=set())
    assert calls(ev) == [] and st["unreached"] == 4, (calls(ev), st)


@case("pointer kept across a call in s-register; argument a0 cleared by the call is not NZ")
def _():
    ev, _ = run("""
    100: lui s1,0x3fce0
    104: lw s1,-120(s1)
    108: li a0,5
    10a: jal 200
    10e: lw a5,12(s1)
    110: jalr a5
    112: ret""")
    assert calls(ev) == [("modules", 12)]
    assert nz(ev) == [False], nz(ev)


@case("NZ from a zero test on a copy (mv token), and its mutation")
def _():
    src = """
    100: mv s0,a0
    102: beqz s0,120
    104: lui a5,0x3fce0
    108: lw a5,-120(a5)
    10c: lw a5,8(a5)
    10e: mv a0,s0
    110: jalr a5
    112: ret
    120: ret"""
    ev, _ = run(src)
    assert nz(ev) == [True], nz(ev)
    ev, _ = run(src.replace("beqz s0,120", "nop"))
    assert nz(ev) == [False], "mutation: guard removed must give NOT-NZ"


@case("loop: a copy of an older definition is not taken as equal to the new one")
def _():
    ev, _ = run("""
    100: lui s2,0x3fce0
    104: lw s2,-120(s2)
    108: mv s1,s0
    10a: lw s0,4(a0)
    10c: beqz s0,108
    10e: mv a0,s1
    110: lw a5,8(s2)
    112: jalr a5
    114: ret""")
    # s1 holds the previous iteration's s0 (same defining pc); only the new s0 is tested
    assert nz(ev) == [False], nz(ev)


@case("stack address and non-zero constant are NZ; constant 0 and an entry argument are not")
def _():
    ev, _ = run("""
    100: addi sp,sp,-16
    102: lui a5,0x3fce0
    106: lw a5,-120(a5)
    10a: lw a5,8(a5)
    10c: addi a0,sp,4
    10e: li a1,7
    110: li a2,0
    112: jalr a5
    114: addi sp,sp,16
    116: ret""")
    e = [x for x in ev if x["kind"] == "CALL"][0]["args"]
    assert (e["a0"]["nz"], e["a1"]["nz"], e["a2"]["nz"], e["a3"]["nz"]) == (True, True, False, False), e


@case("base-agnostic lo12 seed: unknown base found only with lo12 on (and flagged)")
def _():
    src = """
    100: lw a5,-124(s3)
    104: lw a5,16(a5)
    106: jalr a5
    108: ret"""
    ev, _ = run(src)
    assert calls(ev) == [], calls(ev)
    ev, _ = run(src, lo12=True)
    assert calls(ev) == [("osi", 16)], calls(ev)


@case("base-agnostic LWCALL cross-check sees any lw k(base) that reaches a call")
def _():
    ev, _ = run("""
    100: lw a5,8(a0)
    102: lw a5,92(a5)
    104: jalr a5
    106: ret""")
    k = sorted(e["k"] for e in ev if e["kind"] == "LWCALL")
    assert k == [92], k


@case("escapes: table pointer in an argument register at a call and stored to memory")
def _():
    ev, _ = run("""
    100: lui a5,0x3fce0
    104: lw a0,-116(a5)
    108: sw a0,0(s4)
    10a: jal 200
    10e: ret""")
    kinds = sorted(e["kind"] for e in ev)
    assert "ESC-ARG" in kinds and "ESC-STORE" in kinds, kinds


@case("slot write through the pointer is reported")
def _():
    ev, _ = run("""
    100: lui a5,0x3fce0
    104: lw a5,-120(a5)
    108: li a4,0
    10a: sw a4,392(a5)
    10c: ret""")
    w = [(e["table"], e["slot"]) for e in ev if e["kind"] == "SLOT-WRITE"]
    assert w == [("modules", 392)], w


@case("mutation: changing the low 12 bits to a non-table address loses the call")
def _():
    ev, _ = run("""
    100: lui a5,0x3fce0
    104: lw a5,-132(a5)
    108: lw a4,8(a5)
    10c: jalr a4
    10e: ret""")
    assert calls(ev) == [], calls(ev)


@case("indexed table read is reported as CALL-INDEXED, not dropped")
def _():
    ev, _ = run("""
    100: lui a5,0x3fce0
    104: lw a5,-116(a5)
    108: slli a1,a0,0x2
    10a: add a5,a5,a1
    10c: lw a5,0(a5)
    10e: jalr a5
    110: ret""")
    assert [e["kind"] for e in ev if e["kind"].endswith("INDEXED")] == ["SLOT-READ-INDEXED", "CALL-INDEXED"], ev


@case("live-in: an argument register overwritten before use is not read; a pass-through at a call is")
def _():
    B.TRACK_ENTRY = True
    try:
        ev, _ = run("""
    100: li a0,3
    102: add a2,a0,a1
    104: jal 200
    108: ret""")
    finally:
        B.TRACK_ENTRY = False
    li = B.livein_summary(ev)
    # a0 is overwritten; a1 is read by the add; a3..a7 pass through to the call
    assert li["f"] == ["a1", "a3", "a4", "a5", "a6", "a7"], li


@case("live-in: a jump out of the function (tail call, e.g. a __call_ stub) reads every argument register")
def _():
    B.TRACK_ENTRY = True
    try:
        ev, _ = run("""
    100: j 400""")
    finally:
        B.TRACK_ENTRY = False
    assert B.livein_summary(ev)["f"] == B.ARGS


def main():
    bad = 0
    for name, f in CASES:
        try:
            f()
            print("ok  ", name)
        except AssertionError as e:
            bad += 1
            print("FAIL", name, e)
    print(f"{len(CASES) - bad}/{len(CASES)} controls pass")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
