# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Synthetic positive and mutation controls for btptr.py (stdlib; instruction lists, no assembler)."""
import btptr as P


def _ins(text, base=0):
    """'mn op,op; ...' with optional 'call SYM' (flash R_RISCV_CALL pair) -> [[pc, mn, ops, rels]]."""
    out, pc = [], base
    for part in [p.strip() for p in text.split(";") if p.strip()]:
        mn, _, ops = part.partition(" ")
        if mn == "call":
            out.append([pc, "auipc", ["ra", "0x0"], [("R_RISCV_CALL", ops.strip(), 0)]])
            out.append([pc + 4, "jalr", ["ra"], []])
            pc += 8
            continue
        out.append([pc, mn, [o.strip() for o in ops.split(",")] if ops else [], []])
        pc += 4
    return out


def body(text):
    ins = _ins(text)
    return P.analyse(ins, {0: "f"}, "flash", jt=set())


def frame(text, at):
    ins = _ins(text)
    want = {pc for pc, mn, o, r in ins if r and r[0][1] == at}
    ev = P.analyse(ins, {0: "f"}, "flash", jt=set(), want=want)
    return next(iter(ev["calls"].values()))


def regs(ev, k):
    return P._regs(ev).get(f"a{k}")


def main():
    ok = 0

    def check(cond, what):
        nonlocal ok
        assert cond, what
        ok += 1

    # body mode: a direct load through a0
    r = regs(body("lbu a5,5(a0); ret"), 0)
    check(r["loads"] == [[5, 1]] and P.classify(r).startswith("needs"), "direct load")
    # a spilled pointer reloaded after a call is still the entry pointer
    r = regs(body("addi sp,sp,-96; sw a0,92(sp); call g; lw a5,92(sp); lbu a4,3(a5); addi sp,sp,96; ret"), 0)
    check([3, 1] in r["loads"], "spill across a call")
    # mutation: a sub-word store over the spill slot loses the pointer: the load is no longer attributed
    r = regs(body("addi sp,sp,-16; sw a0,12(sp); sb zero,13(sp); lw a5,12(sp); lbu a4,3(a5); ret"), 0)
    check(not r["loads"], "sub-word overwrite (control)")
    # a spill forgotten by a call that receives a stack address below it is lost (fails closed)
    r = regs(body("addi sp,sp,-16; sw a0,12(sp); addi a0,sp,4; call g; lw a5,12(sp); lbu a4,0(a5); ret"), 0)
    check(r["lost"] and P.classify(r).startswith("needs"), "lost spill")
    # stores only: out-parameter; passes only: stub-only; both: free; an escape: needs
    check(P.classify(regs(body("sw zero,0(a1); ret"), 1)) == "free (out-parameter only)", "out-parameter")
    check(P.classify(regs(body("mv a0,a1; call g; ret"), 1)) == "free (stub-only)", "stub-only")
    check(P.classify(regs(body("sw zero,0(a1); mv a0,a1; call g; ret"), 1)).startswith("free (stores and"), "both")
    check(P.classify(regs(body("lui a5,0x3fce0; sw a1,0(a5); ret"), 1)).startswith("needs"), "escape")
    # an index added to the pointer: an unknown-offset load
    r = regs(body("add a5,a0,a2; lbu a4,0(a5); ret"), 0)
    check(["unknown", 1] in r["loads"], "indexed load")
    # A-MASK: a pointer masked to 16 bits is a scalar
    r = regs(body("andi a5,a0,255; lbu a4,0(a5); ret"), 0)
    check(not r["loads"], "A-MASK")

    # caller mode: a constant byte stored before the call
    c = frame("addi sp,sp,-32; li a5,7; sb a5,8(sp); addi a0,sp,8; call target; ret", "target")
    check(c["args"]["a0"] == ["S:-24"] and c["frame"].get("-24") == [7], "stored constant")
    # mutation: a call receiving the object between the store and the call forgets it
    c = frame("addi sp,sp,-32; li a5,7; sb a5,8(sp); addi a0,sp,8; call fill; addi a0,sp,8; call target; ret",
              "target")
    check("-24" not in c["frame"], "callee given the object (control)")
    # a callee given a lower stack address forgets everything above it
    c = frame("addi sp,sp,-48; li a5,7; sb a5,40(sp); addi a0,sp,16; call fill; addi a0,sp,40; call target; ret",
              "target")
    check("-8" not in c["frame"], "callee given a lower address")
    # caller mode: any call between the store and the analysed call forgets the frame (stack-argument words)
    c = frame("addi sp,sp,-96; li a5,7; sb a5,80(sp); call other; addi a0,sp,80; call target; ret", "target")
    check("-16" not in c["frame"], "intervening call forgets the frame")
    c = frame("addi sp,sp,-96; call other; li a5,7; sb a5,80(sp); addi a0,sp,80; call target; ret", "target")
    check(c["frame"].get("-16") == [7], "store after the last call is kept")
    # a function touching its incoming stack area is reported
    ev = body("lw a5,4(sp); sw a5,0(sp); ret")
    check(len(ev["incoming_stack"]) == 2 and ev["incoming_end"][0] == 8, "incoming stack access")
    # a stack address stored to memory: every later call forgets the frame
    c = frame("addi sp,sp,-32; addi a4,sp,8; lui a3,0x3fce0; sw a4,0(a3); li a5,7; sb a5,8(sp); call other; "
              "addi a0,sp,8; call target; ret", "target")
    check("-24" not in c["frame"], "escaped frame")
    # two paths storing 1 and 2: the byte's set is {1, 2}; a path that does not store makes it unknown
    c = frame("addi sp,sp,-32; beqz a1,18; li a5,1; sb a5,8(sp); j 20; nop; li a5,2; sb a5,8(sp); "
              "addi a0,sp,8; call target; ret", "target")
    check(c["frame"].get("-24") == [1, 2], "join of two constants")
    c = frame("addi sp,sp,-32; beqz a1,14; li a5,1; sb a5,8(sp); nop; addi a0,sp,8; call target; ret", "target")
    check("-24" not in c["frame"], "an unwritten path (control)")
    # a non-constant store makes the byte unknown
    c = frame("addi sp,sp,-32; lbu a5,0(a2); sb a5,8(sp); addi a0,sp,8; call target; ret", "target")
    check("-24" not in c["frame"], "non-constant store")
    # a store through an unknown-offset stack address forgets the frame
    c = frame("addi sp,sp,-32; li a5,7; sb a5,8(sp); add a4,sp,a2; sb zero,0(a4); addi a0,sp,8; call target; ret",
              "target")
    check("-24" not in c["frame"], "indexed stack store")
    print(f"selftest: {ok}/{ok} pass")
    return ok


if __name__ == "__main__":
    main()
