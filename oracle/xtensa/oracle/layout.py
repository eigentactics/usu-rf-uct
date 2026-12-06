# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Addresses shared by the retail and the candidate image, and the toolchain.

Both images see the same stub, slot, callback, arena and retail-data addresses, so a pointer or a
function address that reaches an observation has one value in both runs.  Only the candidate's own
text and private data live at addresses the retail image does not have.

  CODE       retail text and literals (ESP32-S3 IRAM window: stores fault, sub-word loads fault)
  CAND_CODE  candidate text and literals (same window)
  STUBS      16 bytes per external function; a code hook at each address records the call
  SLOTS      16 bytes per function-table slot (g_phyFuns, g_coa_funcs_p, ...)
  CALLBACKS  16 bytes per ad-hoc callback a case stores in fixture memory
  RODATA     retail .rodata; CAND_DATA the candidate's .rodata/.data/.bss.  Stores to either fault.
  ARENA      compared memory: scratch, external data symbols, tables, and the retail member's own
             .data/.bss (linked at ARENA + MEMBER_DATA)
"""
import glob
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTO = HERE.parent / "oracle-proto"
REPO = HERE.parents[2]
M32 = 0xFFFFFFFF

CODE, CAND_CODE, CODE_BYTES = 0x40380000, 0x40388000, 0x8000
STUBS, STUB_BYTES, STUB_STEP = 0x40390000, 0x4000, 16
SLOTS, SLOT_BYTES = 0x403A0000, 0x10000
CALLBACKS, CALLBACK_BYTES = 0x403B0000, 0x1000
STOP = 0x403FFFF0
RODATA, RODATA_BYTES = 0x3FC90000, 0x8000
CAND_DATA, CAND_DATA_BYTES = 0x3FC98000, 0x8000
ARENA, ARENA_BYTES = 0x3FCA0000, 0x10000
SCRATCH, EXTERN_DATA, MEMBER_DATA = 0x0000, 0x1000, 0x8000      # offsets inside the arena
STACK_LO, STACK_HI = 0x3FCE0000, 0x3FD00000
SP0 = STACK_HI - 0x100                    # the caller's stack pointer in the clean pass
MMIO_LO, MMIO_HI, MMIO_BYTES = 0x60000000, 0x600D0FFF, 0xD1000
# Window passes (see machine.py).  The deep chain has CHAIN older call8 frames of FRAME bytes.
MODES = ("clean", "deep", "forced")
CHAIN, FRAME = 7, 64
SPD = STACK_HI - 0x200                    # the caller's stack pointer in the deep and forced passes
INSN_BOUND = 500000
PFX = "xtensa-esp32s3-elf-"
CFLAGS = ("-Os", "-mlongcalls", "-ffreestanding", "-fno-common", "-ffunction-sections", "-fdata-sections")


def idf_path():
    return Path(os.environ.get("IDF_PATH") or Path.home() / "esp/esp-idf")


def tool_dir():
    found = sorted(glob.glob(os.path.expanduser("~/.espressif/tools/xtensa-esp-elf/*/xtensa-esp-elf/bin")))
    if not found:
        raise FileNotFoundError("no xtensa-esp-elf toolchain under ~/.espressif/tools (ESP-IDF v6.1.1 export.sh installs it)")
    return Path(found[-1])


def tool(name):
    return tool_dir() / (PFX + name)


def have_toolchain():
    try:
        return tool("gcc").is_file()
    except FileNotFoundError:
        return False
