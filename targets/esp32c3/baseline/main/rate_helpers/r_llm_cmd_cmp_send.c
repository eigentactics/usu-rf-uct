/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

/* The disassembly reads a halfword at the symbol's address plus 14. */
extern const uint16_t sdk_cfg_priv_opts_words[]
    __asm__("sdk_cfg_priv_opts");

uint32_t r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status)
{
    typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*send_fn)(uint8_t *);

    uint8_t *msg = ((alloc_fn)r_modules_funcs_p[50])(0x1101u, 0u, opcode, 1u);

    if (sdk_cfg_priv_opts_words[7] != 0u && status == 0xfeu)
        status = 0u;

    msg[0] = (uint8_t)status;
    return ((send_fn)r_ip_funcs_p[35])(msg);
}
