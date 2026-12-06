/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uintptr_t (*ble_log_raw_callback_t)(uintptr_t, uint16_t *,
                                            uintptr_t, uintptr_t,
                                            uintptr_t);

struct ble_log_dispatch {
    uint32_t reserved;
    ble_log_raw_callback_t raw_export;
};

/*
 * This slot is the word at .LANCHOR2 in ble_log.o. If that anchor is
 * object-local, expose the same slot under this name when linking the
 * replacement; do not allocate a separate slot.
 */
extern struct ble_log_dispatch *ble_log_dispatch_slot __asm__("w59_ble_log_LANCHOR2");

uintptr_t r_ble_log_raw_export(uintptr_t arg0, uintptr_t arg1, uintptr_t arg2)
{
    struct ble_log_dispatch *dispatch = ble_log_dispatch_slot;
    uint16_t raw_id = (uint16_t)arg0;

    if (dispatch == 0)
        return arg0;

    return dispatch->raw_export(2, &raw_id, arg2, arg1, 34);
}
