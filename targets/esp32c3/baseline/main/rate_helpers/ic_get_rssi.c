/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* S3 (Xtensa) port. On RV32 rc_get_trc(arg) receives the caller's a1 (the peer address) untouched, so it gets
 * both of its arguments, (ifx, addr). Xtensa's windowed ABI does not forward it, so the Xtensa build names
 * and passes the address (S3 port-glue audit L2). */
#include <stdint.h>

#include "pp/wdev.h"

extern uint8_t *rc_get_trc(uint8_t ifx, const uint8_t *addr);

int8_t ic_get_rssi(uint8_t ifx, const uint8_t *addr)
{
    const volatile uint8_t *trc = rc_get_trc(ifx, addr);
    if (trc == 0)
        return 31;

    uint8_t raw = trc[3];
    uint8_t offset = *(const volatile uint8_t *)&wDevCtrl.rssi_offset;

    int diff = (uint8_t)(raw - offset);
    return (int8_t)(diff < 128 ? diff : diff - 256);
}
#else
#include <stdint.h>

#include "pp/wdev.h"

/* Retail calls rc_get_trc with its own a0-a1 untouched; the callee compares a1 (the address) (argfix batch, 2026-12-17). */
extern uint8_t *rc_get_trc(uint32_t ifx, const uint8_t *addr);

int8_t ic_get_rssi(uint32_t ifx, const uint8_t *addr)
{
    const volatile uint8_t *trc = rc_get_trc(ifx, addr);
    if (trc == 0)
        return 31;

    uint8_t raw = trc[3];
    uint8_t offset = *(const volatile uint8_t *)&wDevCtrl.rssi_offset;

    int diff = (uint8_t)(raw - offset);
    return (int8_t)(diff < 128 ? diff : diff - 256);
}
#endif
