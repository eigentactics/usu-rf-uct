/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct scan_osi_table {
    uint32_t reserved[5];
    void (*enter)(void);
    void (*leave)(uint32_t);
};

_Static_assert(sizeof(void *) == 4, "Requires the RV32 ILP32 ABI");
_Static_assert(offsetof(struct scan_osi_table, enter) == 20, "Invalid enter slot");
_Static_assert(offsetof(struct scan_osi_table, leave) == 24, "Invalid leave slot");

extern const struct scan_osi_table *volatile r_osi_funcs_p;
extern void *volatile lld_scan_env;

extern void r_ble_log_internal_x1(uint32_t event, const void *env);
extern void r_lld_scan_end(uint32_t);

uint8_t r_lld_scan_stop(void)
{
    r_osi_funcs_p->enter();

    const void *env = lld_scan_env;
    r_ble_log_internal_x1(UINT32_C(0x40010151), env);

    /* Preserve the values in a0 at the scan-end and leave call sites. */
    uint32_t status = 12;
    if (lld_scan_env != NULL) {
        r_lld_scan_end(status);
        status = 0;
    }

    r_osi_funcs_p->leave(status);
    return (uint8_t)status;
}
