/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t aes_cmac_zero[];

/* r_modules_funcs_p[199] = r_aes_alloc(size, continue_cb, res_cb, src_info): it reads
   a0..a3; retail passes entry a2/a3 (res_cb, src_info) through unchanged. */
typedef uint32_t (*aes_s1_prepare_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*aes_s1_finish_fn)(uint32_t, uint8_t *, uint32_t, uint32_t);

uint32_t r_rw_crypto_aes_s1(uint32_t arg0, uint32_t arg1, uint32_t res_cb,
                            uint32_t src_info)
{
    void **table = r_modules_funcs_p;
    aes_s1_prepare_fn prepare = (aes_s1_prepare_fn)table[199];
    void *prepare_arg = table[208];
    uint32_t result = prepare(52u, prepare_arg, res_cb, src_info);

    table = r_modules_funcs_p;
    aes_s1_finish_fn finish = (aes_s1_finish_fn)table[209];
    return finish(result, aes_cmac_zero, arg0, arg1);
}
