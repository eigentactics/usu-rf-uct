/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef const uint8_t *(*get_config_fn)(void);
typedef const uint8_t *(*pop_tx_node_fn)(void *);
typedef void (*free_tx_buf_fn)(uint16_t);

uint32_t r_lld_con_free_all_tx_buf(void)
{
    for (uint32_t i = 0;; ++i) {
        const uint8_t *config = ((get_config_fn)r_plf_funcs_p[14])();
        if (i >= config[13])
            return (uint32_t)(uintptr_t)config;

        uint32_t env_addr = *(const alias_u32 *)(lld_con_env + 4u * i);
        if (env_addr == 0)
            continue;

        void *tx_list = (void *)((uintptr_t)env_addr + 40u);
        for (;;) {
            const uint8_t *node =
                ((pop_tx_node_fn)r_modules_funcs_p[16])(tx_list);
            if (node == 0)
                break;

            uint16_t buf = *(const alias_u16 *)(node + 4);
            ((free_tx_buf_fn)r_ip_funcs_p[51])(buf);
        }
    }
}
