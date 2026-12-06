/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *lld_rpa_renew_env;
extern const uint8_t rwip_priority[];

extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern int32_t r_sch_arb_insert(void *event);

/* Model the a0 value forwarded by the original assertion tail call. */
extern uintptr_t r_assert_err(uint32_t condition, const char *file,
                              uint32_t line);

/*
 * The disassembly does not contain the bytes of .LC0. Bind this reference
 * to the original literal when integrating this unit. A local .LC0 in a
 * separate object must be exported under a link-visible name, and this
 * assembler label changed to match.
 */
extern const char lld_assert_file[] __asm__("w59_lld_LC0");

uintptr_t r_lld_rpa_renew_evt_canceled_cbk(void *event)
{
    if (lld_rpa_renew_env == 0)
        return r_assert_err(0, lld_assert_file, 1193);

    uint8_t *const bytes = event;
    r_ble_log_internal_x1(UINT32_C(0x202800cc), bytes[22]);

    /* Reload the byte after the logging call. */
    bytes[22] = (uint8_t)(bytes[22] + rwip_priority[21]);

    if (r_sch_arb_insert(event) != 0)
        return r_assert_err(0, lld_assert_file, 1188);

    return 0;
}
