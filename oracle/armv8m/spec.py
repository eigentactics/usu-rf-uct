# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shared ABI and fixture records for RAIL accessors."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from hashlib import sha256
import itertools
import json
from pathlib import Path
from typing import NamedTuple

RAM = 0x20000000
PAGE = 4096
FILLS = (0x25, 0xba)
ASSERT_HELPER = "sli_rail_205167ae842e22724c3f35c6430eeddb"
ENTER_CRITICAL = "CORE_EnterCritical"
EXIT_CRITICAL = "CORE_ExitCritical"


def survivor_positions_sha256(positions: Iterable[tuple[int, int]]) -> str:
    """Hash the sorted (byte offset, bit) coordinates of a single-bit sweep."""
    return sha256(json.dumps(sorted(positions), separators=(",", ":")).encode()).hexdigest()


class Register(NamedTuple):
    address: int
    value: int = 0
    width: int = 4
    readable: bool = True
    writable: bool = False
    reads: tuple[int, ...] = ()


class Fixture(NamedTuple):
    ram: bytes
    registers: tuple[int | str, ...]
    fill: int
    mmio: tuple[Register, ...] = ()
    call_results: tuple[tuple[str, int | tuple[int, ...]], ...] = ()
    callbacks: tuple[tuple[int, str], ...] = ()
    call_outputs: tuple[tuple[str, bytes], ...] = ()
    entry_flags: int | None = None
    saved_registers: tuple[tuple[int, int], ...] = ()
    call_writes: tuple[tuple[str, tuple[tuple[int, bytes], ...]], ...] = ()
    readonly_data: tuple[tuple[int, bytes], ...] = ()
    call_registers: tuple[tuple[str, tuple[tuple[int, int], ...]], ...] = ()


@dataclass(frozen=True)
class Call:
    symbol: str
    arguments: tuple[str | None, ...]
    indirect: bool = False
    stack_output: tuple[int, int] | None = None
    ram_output: tuple[int, int] | None = None
    stack_input: tuple[int, int] | None = None
    stack_input_allows_ram: bool = False
    preserves: tuple[int, ...] = ()
    local: bool = False
    result_words: int = 1
    preserves_flags: bool = False


@dataclass(frozen=True)
class Global:
    symbol: str
    address: int
    local_section: str | None = None
    section_anchor: bool = False
    thumb_function: bool = False


@dataclass(frozen=True)
class Accessor:
    symbol: str
    member: str
    source: str
    arguments: tuple[str, ...]
    branch_sites: tuple[int, ...]
    fixtures: Callable[[], Iterable[Fixture]]
    aliases: tuple[str, ...] = ()
    calls: tuple[Call, ...] = ()
    command: str | None = None
    result_words: int = 1
    jump_sites: tuple[tuple[int, int], ...] = ()
    globals: tuple[Global, ...] = ()
    local: bool = False
    instruction_budget: int = 64
    private_frame: bool = False
    resume_after_it_store: bool = False
    additional_layouts: tuple[tuple[int, int], ...] = ()

    @property
    def section(self):
        return f".text.{self.symbol}"

    @property
    def replacement(self):
        return Path(self.source).with_suffix(".o").name

    @property
    def exports(self):
        return (self.symbol, *self.aliases)


def sweep(case, *axes):
    return itertools.starmap(case, itertools.product(*axes, FILLS))
