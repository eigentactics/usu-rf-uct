/*
 * Reconstructed EFR32xG21 RAIL PA calibration option forwarding.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#include <stdbool.h>

extern void sli_rail_fdb72a38ba19fe991e9d245e317c2d16(bool enabled);

void RAIL_EnablePaCal(bool enabled)
{
    sli_rail_fdb72a38ba19fe991e9d245e317c2d16(enabled);
}
