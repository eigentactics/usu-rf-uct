/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const unsigned char *lld_sync_env[];

extern uint32_t r_lld_rxdesc_check_hack(uint32_t sync_id);
extern void r_lld_rxdesc_free(uint32_t value);
extern void r_lld_sync_process_pkt_rx_aux_sync_ind(uint32_t sync_id,
                                                 uint32_t flag);
extern uint32_t r_lld_sync_process_pkt_rx_pkt_check(uint32_t sync_id,
                                                  uint32_t flag);

uint32_t r_lld_sync_process_pkt_rx(uint32_t sync_id)
{
    const unsigned char *const env = lld_sync_env[sync_id];

    for (;;) {
        uint32_t value = r_lld_rxdesc_check_hack(sync_id);
        if (value == 0)
            return value;

        const uint16_t len = *(const volatile uint16_t *)(env + 82);
        const unsigned char state = *(const volatile unsigned char *)(env + 99);

        if (len <= 1650u) {
            const uint32_t flag = (state == 0);
            r_lld_sync_process_pkt_rx_aux_sync_ind(sync_id, flag);
            value = r_lld_sync_process_pkt_rx_pkt_check(sync_id, flag);
        }

        r_lld_rxdesc_free(value);
    }
}
