# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""MMIO stores, in order and against the calls (mmiow; verifier-audit-01 class K).

The families record MMIO stores only inside the ranges their own hooks cover (most:
0x60000000..0x60040fff as "mmio_w" records in band_calls). A store elsewhere in the mapped
peripheral space (0x60041000..0x60043fff, 0x600c0000..) was compared only through what it left
behind: the final page (widemem) and what later loads read (mmio_loads). Two shapes passed:

  K3  r_rf_sleep_hack pulses bit 4 of 0x60042000 (set, then clear): same final value, same loads;
  K4  r_rwip_wakeup clears bit 31 of 0x60042000 after the timer writes instead of before.

mmiow records every emulated store into the peripheral window (PERIPH_LO..PERIPH_HI, hooked
ones included) as (call ordinal, address, size, value), where the call ordinal is how many
recorded calls (band_calls records other than "mmio_w") the run had made before the store. The
candidate's list must equal retail's on every case. The ordinal makes a store that moves
across a callee call fail too (write-then-call against call-then-write), which the order of
the stores alone cannot show (integrator review #819).

The harness's own writes (Python mem_write: the MMIO fills and read models) are not emulated
stores and are not recorded. Loads are mmio_loads' business.
"""

PERIPH_LO, PERIPH_HI = 0x60000000, 0x600fffff

# Opt-out only: body name -> written reason. Starts empty.
MMIOW_EXEMPT = {}


def exempt_reason(name):
    reason = MMIOW_EXEMPT.get(name)
    if reason is not None and not (isinstance(reason, str) and reason.strip()):
        raise ValueError(f"MMIOW_EXEMPT[{name!r}] needs a written reason")
    return reason


class Tracker:
    """Per-Machine: the stores of the current run and the count of recorded calls so far."""

    def __init__(self, cpu, uc):
        self.reset()
        cpu.hook_add(uc.UC_HOOK_MEM_WRITE, self.on_write, begin=PERIPH_LO, end=PERIPH_HI)

    def reset(self):
        self.stores = []
        self.calls = 0

    def on_call(self):
        self.calls += 1

    def on_write(self, cpu, access, address, size, value, user_data):
        self.stores.append((self.calls, address, size, value & ((1 << (8 * size)) - 1)))


def difference(expected, actual):
    """None if the two store lists are equal, else where they first differ (for the receipt)."""
    if expected == actual:
        return None
    n = next((i for i, (x, y) in enumerate(zip(expected, actual)) if x != y), min(len(expected), len(actual)))
    show = lambda seq: ([seq[n][0], hex(seq[n][1]), seq[n][2], hex(seq[n][3])] if n < len(seq) else None)
    return dict(position=n, retail_stores=len(expected), candidate_stores=len(actual),
                retail=show(expected), candidate=show(actual))
