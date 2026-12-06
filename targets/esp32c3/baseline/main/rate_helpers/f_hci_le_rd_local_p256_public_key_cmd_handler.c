/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void *p_llm_env;
extern uint8_t rwip_param[];

typedef void (*cmd_status_fn)(uint32_t, uint32_t);
typedef uint32_t (*param_get_fn)(uint32_t, uint8_t *, uint8_t *);
typedef void (*key_generate_fn)(uint8_t *, uint32_t);
typedef void (*key_start_fn)(uint8_t *, uint32_t, uint32_t);

typedef param_get_fn param_get_slot __attribute__((__may_alias__));

uint32_t f_hci_le_rd_local_p256_public_key_cmd_handler(uint32_t unused,
                                                     uint32_t opcode)
{
    (void)unused;
    ((cmd_status_fn)r_ip_funcs_p[1212 / 4])(opcode, 0);

    /* The flag is immediately before the length byte in the original frame. */
    uint8_t param[2];
    param[1] = 1;
    uint8_t *key = (uint8_t *)p_llm_env + 164;
    const param_get_slot *get_slot = (const param_get_slot *)(const void *)rwip_param;

    if ((*get_slot)(130, &param[1], &param[0]) != 0)
        param[0] = 0;

    param[1] = 32;
    if (param[0] != 0 && (*get_slot)(128, &param[1], key) != 0)
        param[0] = 0;

    if (param[0] == 0)
        ((key_generate_fn)r_modules_funcs_p[880 / 4])(key, 0);

    ((key_start_fn)r_modules_funcs_p[876 / 4])(key, 8, 0);
    return 0;
}
