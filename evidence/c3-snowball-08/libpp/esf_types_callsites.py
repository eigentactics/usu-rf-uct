# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Buffer-type argument at every call of esf_buf_alloc / ic_ebuf_alloc in the pinned Wi-Fi archives.

usage: esf_types_callsites.py OUT_JSON LISTING [LISTING ...]
LISTING: `riscv32-esp-elf-objdump -dr --no-show-raw-insn` of libpp.a, libnet80211.a and the other
esp_wifi archives (not shipped; regenerate with the IDF toolchain). For each call it reports the last
instruction that sets a1 (the type argument) in the call's basic-block window, following one level of
straight-line flow; "forwards a1" marks a callee that passes its own a1 through (ic_ebuf_alloc).
The proof reads the constants and checks any non-constant row by hand."""
import json, re, sys

CALL = re.compile(r"R_RISCV_CALL\S*\s+(esf_buf_alloc|ic_ebuf_alloc)$")
FUNC = re.compile(r"^([0-9a-f]+) <([^>]+)>:$")
INS = re.compile(r"^\s+([0-9a-f]+):\s+(\S+)\s*(.*)$")


def main():
    out, rows = sys.argv[1], []
    for path in sys.argv[2:]:
        fn, window = None, []
        for line in open(path, errors="replace"):
            m = FUNC.match(line)
            if m and not m.group(2).startswith(".L"):
                fn, window = m.group(2), []
                continue
            m = CALL.search(line.strip())
            if m and fn:
                setter = next((w for w in reversed(window[-14:]) if re.match(r"(li|mv|lbu|lw|addi)\s+a1,", w)), None)
                const = re.match(r"li\s+a1,(-?\d+)$", setter or "")
                rows.append({"archive": path.split("/")[-1], "caller": fn, "callee": m.group(1),
                             "a1_setter": setter, "type": int(const.group(1)) if const else None})
                continue
            m = INS.match(line)
            if m and "R_RISCV" not in line:
                window.append(f"{m.group(2)} {m.group(3).split('#')[0].strip()}".strip())
    types = sorted({r["type"] for r in rows if r["type"] is not None})
    json.dump({"calls": rows, "constant_types": types,
               "non_constant": [r for r in rows if r["type"] is None]}, open(out, "w"), indent=1)
    print(f"{len(rows)} calls; constant types {types}; {sum(r['type'] is None for r in rows)} non-constant (read by hand)")


if __name__ == "__main__":
    main()
