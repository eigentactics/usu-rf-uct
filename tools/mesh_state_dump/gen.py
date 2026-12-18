#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Entry-state dump wrappers for retail libmesh bodies (c3-snowball-08 option ii; opt-in C3_STATE_DUMP_DIR).

Per target body F (a GLOBAL retail function that takes no stack arguments), this writes a C wrapper

    uint64_t __wrap_F(a0..a7) { c3sd_record(ID, a0..a7); return __real_F(a0..a7); }

linked with --wrap=F, so every call from another object records, on F's first K entries: the eight
argument registers; the bytes of every writable libmesh data object F's retail section references
(refs.py); and, for each argument register holding a DRAM address, PTR bytes from there. The dump is
printed at the end of the diagnostic as STATE lines (tools/mesh_state_dump/to_cases.py reads them).

Addresses come from the linker map of a first build of the same image (--map); without --map the
table holds zeros (that build records registers and pointer bytes only) and has the same size, so the
second build's layout is unchanged. --check-map MAP2 verifies that every recorded address is the
same in the second build's map.

    python3 -B tools/mesh_state_dump/gen.py --refs REFS.json --members DIR --out OUTDIR [--map MAP] [--k 3] [--ptr 96]
    python3 -B tools/mesh_state_dump/gen.py --refs REFS.json --members DIR --check-map MAP1 MAP2
"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refs as refsmod  # noqa: E402

DRAM = (0x3FC80000, 0x3FCE0000)


def map_addresses(map_path):
    """{(section name, member .o): address} for libmesh.a input sections in an ld map."""
    out = {}
    lines = Path(map_path).read_text(errors="replace").splitlines()
    pat = re.compile(r"\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+\S*libmesh\.a\((\S+\.o)\)")
    for i, line in enumerate(lines):
        s = line.strip()
        if not re.match(r"^\.(s?bss|s?data)\.\S+", s):
            continue
        name = s.split()[0]
        rest = s[len(name):]
        m = pat.match(rest) if rest.strip() else (pat.match(lines[i + 1]) if i + 1 < len(lines) else None)
        if m:
            out[(name, m.group(3))] = (int(m.group(1), 16), int(m.group(2), 16))
    return out


def stack_args(member, body):
    """True if the retail body may read incoming stack arguments (loads at or above its frame)."""
    text = subprocess.run([str(refsmod.BIN / "riscv32-esp-elf-objdump"), "-d", "--no-show-raw-insn",
                           f"--disassemble={body}", member], capture_output=True, text=True).stdout
    frame, stored = 0, set()
    for line in text.splitlines():
        m = re.match(r"\s+[0-9a-f]+:\s+(\S+)\s+(.*)", line)
        if not m:
            continue
        op, args = m.groups()
        a = re.match(r"sp,sp,(-?\d+)", args.replace(" ", ""))
        if op in ("addi", "c.addi16sp") and a and int(a.group(1)) < 0 and frame == 0:
            frame = -int(a.group(1))
            continue
        s = re.match(r"\w+,(-?\d+)\(sp\)", args.replace(" ", ""))
        if s and op.startswith("s"):
            stored.add(int(s.group(1)))
        elif s and op.startswith("l") and int(s.group(1)) >= frame and int(s.group(1)) not in stored:
            return True
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refs", required=True)
    ap.add_argument("--members", required=True)
    ap.add_argument("--out")
    ap.add_argument("--map")
    ap.add_argument("--check-map", nargs=2)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--ptr", type=int, default=96)
    ap.add_argument("--log-bytes", type=int, default=40 * 1024)
    args = ap.parse_args(argv)
    refs = json.loads(Path(args.refs).read_text())
    members = {f: refsmod.Member(os.path.join(args.members, f)) for f in sorted(os.listdir(args.members)) if f.endswith(".o")}

    if args.check_map:
        a, b = map_addresses(args.check_map[0]), map_addresses(args.check_map[1])
        moved = sorted(k for k in a if a[k] != b.get(k))
        print(f"{len(a)} libmesh data sections; {len(moved)} moved: {moved[:8]}")
        return 1 if moved else 0

    addrs = map_addresses(args.map) if args.map else {}
    bodies, skipped = [], {}
    for body, info in sorted(refs.items()):
        if "error" in info:
            skipped[body] = info["error"]; continue
        m = members[info["member"]]
        sym = next((s for s in m.symbols if s["name"] == body and s["type"] == "FUNC"), None)
        if sym is None or sym["bind"] != "GLOBAL":
            skipped[body] = "not a global symbol (--wrap cannot reach it)"; continue
        if stack_args(m.path, body):
            skipped[body] = "may read incoming stack arguments"; continue
        globs = []
        for d in info["data"]:
            key = (d["section"], info["member"])
            addr, size = addrs.get(key, (0, d["size"]))
            globs.append((d["name"], d["section"], addr, min(size or d["size"], 512)))
        bodies.append((body, info["member"], globs))
    if not args.out:
        print(json.dumps({"bodies": len(bodies), "skipped": skipped}, indent=1)); return 0
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    flat, index = [], []
    for body, member, globs in bodies:
        index.append((len(flat), len(globs)))
        flat.extend(globs)
    c = ["// Generated by tools/mesh_state_dump/gen.py (c3-snowball-08 option ii). Do not edit.",
         "#include <stdint.h>", "#include <stdio.h>", "#include \"esp_attr.h\"", "",
         f"#define C3SD_N {len(bodies)}", f"#define C3SD_K {args.k}", f"#define C3SD_PTR {args.ptr}",
         f"#define C3SD_LOG_BYTES {args.log_bytes}",
         f"#define C3SD_DRAM_LO 0x{DRAM[0]:08x}u", f"#define C3SD_DRAM_HI 0x{DRAM[1]:08x}u",
         "typedef struct { uint32_t addr; uint16_t size; } c3sd_global_t;",
         "typedef struct { uint16_t first, count; } c3sd_body_t;",
         "static const DRAM_ATTR c3sd_global_t c3sd_globals[] = {"]
    for name, sec, addr, size in flat:
        c.append(f"    {{0x{addr:08x}u, {size}}},  // {sec}")
    if not flat:
        c.append("    {0, 0},")
    c.append("};")
    c.append("static const DRAM_ATTR c3sd_body_t c3sd_bodies[C3SD_N] = {")
    for (first, count), (body, member, _) in zip(index, bodies):
        c.append(f"    {{{first}, {count}}},  // {body} ({member})")
    c.append("};")
    c.append("static const char *const c3sd_names[C3SD_N] = {" + ", ".join(f'"{b}"' for b, _, _ in bodies) + "};")
    c.append(r'''static DRAM_ATTR uint8_t c3sd_log[C3SD_LOG_BYTES];
static DRAM_ATTR uint32_t c3sd_used, c3sd_dropped;
static DRAM_ATTR uint8_t c3sd_count[C3SD_N];
static DRAM_ATTR uint32_t c3sd_calls[C3SD_N];

static IRAM_ATTR void c3sd_put(const void *src, uint32_t n)
{
    const uint8_t *s = src;
    for (uint32_t i = 0; i < n; i++) {
        c3sd_log[c3sd_used++] = s[i];
    }
}

static IRAM_ATTR int c3sd_dram(uint32_t a, uint32_t n)
{
    return a >= C3SD_DRAM_LO && a < C3SD_DRAM_HI && n <= C3SD_DRAM_HI - a;  // no wraparound (a = -1 is common)
}

// Record one entry: header (id, call number, a0..a7), then each data object (address, size, bytes),
// then for each argument register a flag byte and, if it holds a DRAM address, C3SD_PTR bytes.
IRAM_ATTR void c3sd_record(uint32_t id, const uint32_t *regs)
{
    uint32_t mstatus;
    __asm__ volatile("csrrci %0, mstatus, 8" : "=r"(mstatus));
    uint32_t call = ++c3sd_calls[id];
    if (c3sd_count[id] < C3SD_K) {
        const c3sd_body_t *b = &c3sd_bodies[id];
        uint32_t need = 2 + 2 + 4 + 32;
        for (uint32_t g = 0; g < b->count; g++) {
            need += 6 + c3sd_globals[b->first + g].size;
        }
        for (int r = 0; r < 8; r++) {
            need += 1 + (c3sd_dram(regs[r], C3SD_PTR) ? C3SD_PTR : 0);
        }
        if (c3sd_used + need > C3SD_LOG_BYTES) {
            c3sd_dropped++;
        } else {
            c3sd_count[id]++;
            uint16_t magic = 0xC35D, ident = (uint16_t)id;
            c3sd_put(&magic, 2);
            c3sd_put(&ident, 2);
            c3sd_put(&call, 4);
            c3sd_put(regs, 32);
            for (uint32_t g = 0; g < b->count; g++) {
                const c3sd_global_t *d = &c3sd_globals[b->first + g];
                c3sd_put(&d->addr, 4);
                c3sd_put(&d->size, 2);
                if (d->addr) {
                    c3sd_put((const void *)d->addr, d->size);
                } else {
                    for (uint32_t i = 0; i < d->size; i++) {
                        c3sd_log[c3sd_used++] = 0;
                    }
                }
            }
            for (int r = 0; r < 8; r++) {
                uint8_t flag = c3sd_dram(regs[r], C3SD_PTR);
                c3sd_put(&flag, 1);
                if (flag) {
                    c3sd_put((const void *)regs[r], C3SD_PTR);
                }
            }
        }
    }
    __asm__ volatile("csrw mstatus, %0" ::"r"(mstatus));
}

// Printed by the diagnostic at the end of the run (tools/leaf-campaign/probe.c, C3_STATE_DUMP).
void c3_state_dump_print(void)
{
    for (uint32_t i = 0; i < C3SD_N; i++) {
        printf("STATEMAP %u %s calls=%u recorded=%u\n", (unsigned)i, c3sd_names[i], (unsigned)c3sd_calls[i],
               (unsigned)c3sd_count[i]);
    }
    for (uint32_t i = 0; i < c3sd_used; i += 48) {
        printf("STATELOG %06x ", (unsigned)i);
        for (uint32_t j = i; j < i + 48 && j < c3sd_used; j++) {
            printf("%02x", c3sd_log[j]);
        }
        printf("\n");
    }
    printf("STATE done bytes=%u dropped=%u k=%u ptr=%u\n", (unsigned)c3sd_used, (unsigned)c3sd_dropped, C3SD_K,
           C3SD_PTR);
}
''')
    for i, (body, member, _) in enumerate(bodies):
        args8 = ", ".join(f"uint32_t a{j}" for j in range(8))
        names8 = ", ".join(f"a{j}" for j in range(8))
        c.append(f"extern uint64_t __real_{body}({args8});")
        c.append(f"IRAM_ATTR uint64_t __wrap_{body}({args8})")
        c.append("{")
        c.append(f"    uint32_t regs[8] = {{{names8}}};")
        c.append(f"    c3sd_record({i}, regs);")
        c.append(f"    return __real_{body}({names8});")
        c.append("}")
    (out / "c3sd_wrappers.c").write_text("\n".join(c) + "\n")
    (out / "wrap-symbols.txt").write_text(";".join(b for b, _, _ in bodies) + "\n")
    (out / "manifest.json").write_text(json.dumps(
        {"bodies": [{"id": i, "name": b, "member": m, "globals": [dict(name=n, section=s, addr=a, size=z) for n, s, a, z in g]}
                    for i, (b, m, g) in enumerate(bodies)],
         "skipped": skipped, "k": args.k, "ptr": args.ptr, "map": bool(args.map)}, indent=1) + "\n")
    print(f"{len(bodies)} bodies wrapped, {len(skipped)} skipped; {len(flat)} data objects; "
          f"addresses {'from map' if args.map else 'zero (first build)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
