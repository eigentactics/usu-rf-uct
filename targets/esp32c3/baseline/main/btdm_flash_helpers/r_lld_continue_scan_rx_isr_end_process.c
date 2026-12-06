/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char **lld_scan_env;

extern const unsigned char *r_sdk_config_get_opts_ext(void);
extern void r_assert_err(uint32_t condition, const char *text, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t code, uint32_t activity);

/* Capture the raw RV32 a0 value left by this call. */
extern uint32_t scan_trunc_ind_raw(uint32_t activity)
    __asm__("r_lld_scan_trunc_ind");

/*
 * The disassembly identifies the assertion data only by its relocation.
 * The link must expose the original lld_scan.o .LC0 under this name;
 * a standalone translation unit cannot recover its contents.
 */
extern const char scan_assert_text[] __asm__("w59_lld_scan_LC0");

uint32_t r_lld_continue_scan_rx_isr_end_process(uint32_t activity)
{
    volatile unsigned char *env =
        lld_scan_env[activity & UINT32_C(0x3fffffff)];
    const unsigned int state = env[62];
    const unsigned int pending = env[61];
    uint32_t result = activity;

    if (state == 2 || (env[67] == 0 && state == 1)) {
        if (pending == 3) {
            const volatile unsigned char *opts = r_sdk_config_get_opts_ext();

            if (opts[24] == 0)
                r_assert_err(0, scan_assert_text, 1360);

            r_ble_log_internal_x1(UINT32_C(0x40410145), activity);
            result = scan_trunc_ind_raw(activity);
        }

        env[62] = 0;
        env[61] = 0;
    } else if (pending == 2) {
        env[61] = 0;
    }

    return result;
}
