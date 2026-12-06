#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The exception handlers the Unicorn engine runs in guest memory (vectors.S), and the alloca exception.

 1. Handler bytes.  The six window vectors equal the ESP32-S3 mask ROM's.  Given an ESP32-S3
    ESP-IDF application ELF (any v6.1.1 app has them; the silicon conformance image is one), the
    window vectors, all of _xt_alloca_exc and the instructions of the user-vector dispatch that
    lead to it equal that image's, byte for byte where the code is position-independent and by
    opcode and operands where a displacement depends on where IDF links the dispatcher.
 2. movsp with the caller's frame spilled (the Alloca exception), for a caller that used call4,
    call8 and call12: the engine enters _UserExceptionVector, _xt_alloca_exc picks the matching
    underflow handler, and what the probe records equals xtemu's, as do spills, fills, the
    instruction count and the stack bytes.
 3. With the handler switched off (GUEST_EXC = 0, what the engine did before) the same probe
    stops with an Alloca fault: the negative control.

Usage: test_handlers.py [IDF_APP.elf]
"""
import hashlib, subprocess, sys
from pathlib import Path
from uxt_test import *

ROM = Path.home() / ".espressif/tools/esp-rom-elfs/20260528/esp32s3_rev0_rom.elf"
WINDOW = {"_WindowOverflow4": 15, "_WindowUnderflow4": 15, "_WindowOverflow8": 30, "_WindowUnderflow8": 30,
          "_WindowOverflow12": 42, "_WindowUnderflow12": 42}


def image_bytes(elf, address, size):
    for vaddr, data, memsz, flags in elf.segments:
        if vaddr <= address and address + size <= vaddr + len(data):
            return data[address - vaddr:address - vaddr + size]
    raise KeyError(hex(address))


def disassembly(path, symbol, count):
    """[(mnemonic, operands without the target address)] of the first `count` instructions at symbol."""
    listing = subprocess.run([tool("objdump"), "-d", f"--disassemble={symbol}", str(path)], check=True,
                             capture_output=True, text=True).stdout
    rows = []
    for line in listing.splitlines():
        parts = line.split("\t")
        if len(parts) >= 3 and parts[0].strip().endswith(":"):
            operands = parts[3].split("<")[0].strip() if len(parts) > 3 else ""
            # a branch or call target is printed as an absolute address: keep the registers and immediates only
            operands = ", ".join(o for o in (x.strip() for x in operands.split(",")) if not o.startswith(("40", "0x40")))
            rows.append((parts[2].strip(), operands))
    return rows[:count]


def handler_bytes(idf):
    blob, symbols = ucxt.vectors_image()
    rom = xtelf.Elf(ROM)
    base = 0x40000000
    same = all(blob[symbols[name]:symbols[name] + size] == image_bytes(rom, base + symbols[name], size) for name, size in WINDOW.items())
    check(same, f"window vectors == ESP32-S3 mask ROM ({sum(WINDOW.values())} bytes at VECBASE+{sorted(hex(symbols[n]) for n in WINDOW)})")
    if idf is None:
        print("SKIP  no ESP-IDF application ELF given: _xt_alloca_exc and the user-vector dispatch not compared with a build of IDF")
        return
    app = xtelf.Elf(idf)
    vec = app.symbols["_WindowOverflow4"][0]
    sizes = dict(WINDOW, _xt_alloca_exc=45)
    same = all(app.symbols[name][0] - vec == symbols[name] and
               blob[symbols[name]:symbols[name] + size] == image_bytes(app, app.symbols[name][0], size) for name, size in sizes.items())
    check(same, f"window vectors and _xt_alloca_exc == {idf.name}: same offsets from the vector base, same {sum(sizes.values())} bytes")
    ours = HERE / "build/vectors.elf"
    for symbol, count in (("_UserExceptionVector", 2), ("_xt_to_alloca_exc", 2), ("_xt_user_exc", 2), ("_xt_handle_exc", 2)):
        a, b = disassembly(idf, symbol, count), disassembly(ours, symbol, count)
        check(a == b and len(a) == count, f"{symbol}: first {count} instruction(s) as in {idf.name}: {b}")
    check(app.symbols["_UserExceptionVector"][0] - vec == symbols["_UserExceptionVector"] == 0x340,
          "_UserExceptionVector at VECBASE+0x340 in both")


def alloca(elf):
    for size in (4, 8, 12):
        seen = {}
        for engine in ENGINES:
            xt = machine(engine, elf)
            kind, value = outcome(xt, elf, f"alloca_a{size}", [DATA], count=2_000_000)
            words = [int.from_bytes(xt.mem_read(DATA + 4 * i, 4), "little") for i in range(5)]
            stack = hashlib.sha256(xt.mem_read(rt.STACK_LO, rt.STACK_HI - rt.STACK_LO)).hexdigest()[:16]
            seen[engine] = dict(result=(kind, value), words=words, spills=xt.spills, fills=xt.fills, icount=xt.icount, stack=stack)
            if engine == "unicorn":
                taken, hits = xt.alloca_exceptions, dict(xt.vector_hits)
        x, u = seen["xtemu"], seen["unicorn"]
        before, after, a3 = u["words"][:3]
        # after movsp the caller's frame is live again: its WindowStart bit sits `size / 4` windows below B
        expected_after = 1 | 1 << (16 - size // 4)
        check(x == u and taken == 1 and x["result"][0] == "value" and (before, after, a3) == (1, expected_after, 0x333),
              f"alloca, caller by call{size}: probe record, spills/fills ({u['spills']}/{u['fills']}), instruction count ({u['icount']}) "
              f"and stack bytes identical; unicorn took {taken} Alloca exception through _xt_alloca_exc; relative WindowStart "
              f"{before:#06x} -> {after:#06x}; underflow vector entries {({hex(k): v for k, v in sorted(hits.items()) if k & 0x40})}")
        if x != u:
            print("      xtemu  ", x, "\n      unicorn", u)
    got = {engine: outcome(machine(engine, elf), elf, "alloca_live", []) for engine in ENGINES}
    check(got["xtemu"] == got["unicorn"] == ("value", 0x5A), "movsp with the caller's frame live: no exception on either engine")
    # negative control: without the guest handler the engine stops at the exception, as the spike did
    xt = machine("unicorn", elf)
    xt.guest_exc = 0
    kind, value = outcome(xt, elf, "alloca_a8", [DATA], count=2_000_000)
    check(kind == "fault" and "Alloca" in value, f"negative control, GUEST_EXC = 0: {kind} {value[:70]}")


def main():
    elf = probes()
    handler_bytes(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    alloca(elf)
    finish()


if __name__ == "__main__":
    main()
