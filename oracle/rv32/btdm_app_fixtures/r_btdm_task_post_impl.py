# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""r_btdm_task_post_impl: compare the ets_printf format text (string-audit-claude).

The wave stubs record ets_printf by name only, so the C's placeholder "" format passed
every case that reaches the log. Retail passes 'Send Queue Failed\n' (the body's only
ets_printf format; tools/string_audit.py lists it). The snapshot is its 19 bytes
with the NUL, read from a0, so it never reads past the retail literal."""

CALLBACK_MEMORY = {"ets_printf": 19}
