/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *lld_con_env[];
extern void *r_sdk_config_get_opts(void);
extern void *r_co_list_pop_front(void *list);
extern void r_ble_util_buf_acl_tx_free(uint16_t buffer);

void *r_lld_con_free_all_tx_buf(void)
{
    for (unsigned int i = 0; ; ++i) {
        void *opts = r_sdk_config_get_opts();
        if (i >= ((const unsigned char *)opts)[13])
            return opts;

        unsigned char *env = lld_con_env[i];
        if (env != 0) {
            void *list = env + 40;
            const unsigned char *node;

            while ((node = r_co_list_pop_front(list)) != 0) {
                uint16_t buffer = (uint16_t)((unsigned int)node[4] |
                                             ((unsigned int)node[5] << 8));
                r_ble_util_buf_acl_tx_free(buffer);
            }
        }
    }
}
