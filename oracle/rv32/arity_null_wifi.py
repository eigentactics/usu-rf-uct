# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""NULL pointer arguments for the Wi-Fi lane (libnet80211.a, libpp.a) of arity-crossarchive-01.

Loaded by arity_null_args.py (see its docstring for the format). The Wi-Fi families
(wave8..30, wave31, wave39..42) build their arguments by hand, so a corrected prototype
is matched by editing the body's own case block; this registry lists only bodies whose
cases come from a family's generic loop and whose retail body NULL-checks a pointer.
Evidence: evidence/arity-crossarchive-01/wifi/.
"""

NULL_ARGS = {}
NULL_CASES_BY_BODY = {}
PTR_FILL = frozenset()
