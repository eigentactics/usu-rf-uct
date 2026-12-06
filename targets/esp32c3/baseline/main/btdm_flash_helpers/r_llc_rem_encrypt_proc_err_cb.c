/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const unsigned char *volatile llc_env[];

extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);

/* Model the tail calls' RV32 a0 results as uint32_t. */
extern uint32_t r_assert_param(uint32_t link_id, uint32_t error_type,
                               const char *file, uint32_t line);
extern uint32_t r_llc_rem_encrypt_proc_continue_eco(uint32_t link_id,
                                                   uint32_t state,
                                                   uint32_t status);

/*
 * The disassembly identifies the literal by relocation but does not include
 * its bytes. The replacement build must supply the original literal at .LC0.
 */
extern const char assert_file[] __asm__("w59_llc_encrypt_LC0");

uint32_t r_llc_rem_encrypt_proc_err_cb(uint32_t link_id, uint32_t error_type,
                                     const void *parameter)
{
    const volatile unsigned char *env = llc_env[link_id];

    if (error_type == 0) {
        uint32_t status = *(const volatile unsigned char *)parameter;
        return r_llc_rem_encrypt_proc_continue_eco(link_id, 19, status);
    }

    if ((uint8_t)(error_type - 1u) <= 2u) {
        if ((env[68] & 3u) != 0)
            return r_llc_rem_encrypt_proc_continue_eco(link_id, 19, 61);

        return link_id;
    }

    r_ble_log_internal_x1(UINT32_C(0x804f009e), (error_type << 8) | link_id);
    return r_assert_param(link_id, error_type, assert_file, 1558);
}
