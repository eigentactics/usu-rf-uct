/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t *volatile llc_env[];

/* Model the RV32 a0 result, including for tail calls to routines whose
   source-level return type may be void. */
extern uint32_t r_llc_loc_encrypt_proc_continue(uint32_t link_id,
                                                uint32_t state,
                                                uint32_t status);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uint32_t r_assert_param(uint32_t link_id, uint32_t error_type,
                               const char *file, uint32_t line);

/* Bind this symbol to the original .LC0 data at link time. The listing
   identifies the relocation target but does not include its contents. */
extern const char llc_encrypt_err_cb_assert_file[] __asm__("w59_llc_encrypt_LC0");

uint32_t r_llc_loc_encrypt_proc_err_cb(uint32_t link_id,
                                       uint32_t error_type,
                                       const void *param)
{
    const uint8_t *env = llc_env[link_id];
    const uint8_t *data = param;
    uint32_t status;

    switch (error_type) {
    case 0:
        status = data[0];
        break;
    case 1:
        status = 26;
        break;
    case 2:
        status = data[1];
        break;
    case 3:
        if (data[1] == 3) {
            status = data[2];
        } else {
            if ((env[68] & 3u) == 0)
                return link_id;
            status = 61;
        }
        break;
    default:
        r_ble_log_internal_x1(UINT32_C(0x804f009d),
                              (error_type << 8) | link_id);
        return r_assert_param(link_id, error_type,
                              llc_encrypt_err_cb_assert_file, 1516);
    }

    return r_llc_loc_encrypt_proc_continue(link_id, 9, status);
}
