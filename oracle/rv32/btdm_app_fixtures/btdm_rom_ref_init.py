# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""btdm_rom_ref_init: compare the ets_printf format text (string-audit-claude).

The wave stubs record ets_printf by name only, so the C's placeholder "" format passed
every case that reaches the log. Retail passes 'BD_ADDR: %02X:%02X:%02X:%02X:%02X:%02X\n' (the body's only
ets_printf format; tools/string_audit.py lists it). The snapshot is its 40 bytes
with the NUL, read from a0, so it never reads past the retail literal."""

CALLBACK_MEMORY = {"ets_printf": 40}
