/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern const unsigned char *r_sdk_config_get_opts(void);
extern const unsigned char *llc_env[];
extern void r_lld_con_pref_slave_latency_set(uint32_t link_id,
                                            uint16_t latency);
extern void r_llc_cmd_cmp_send(uint32_t link_id, uint32_t opcode,
                               uint8_t status);

int hci_vs_set_pref_slave_latency_cmd_handler(uint32_t link_id,
                                             const void *params,
                                             uint32_t opcode)
{
    const unsigned char *opts = r_sdk_config_get_opts();
    uint8_t status = 12;

    if (link_id < opts[13]) {
        const unsigned char *env = llc_env[link_id];

        if (env != NULL && (env[68] & 3u) != 3u) {
            uint16_t latency;

            memcpy(&latency, (const unsigned char *)params + 2,
                   sizeof latency);
            r_lld_con_pref_slave_latency_set(link_id, latency);
            status = 0;
        }
    }

    r_llc_cmd_cmp_send(link_id, opcode, status);
    return 0;
}
