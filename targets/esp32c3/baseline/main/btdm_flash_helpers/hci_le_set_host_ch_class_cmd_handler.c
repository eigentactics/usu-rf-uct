/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t *p_llm_env;

extern uint32_t r_co_nb_good_le_channels(const uint8_t *channel_map);
extern void r_ke_timer_set(uint16_t timer_id, uint16_t task_id, uint32_t delay);
extern void r_ke_timer_clear(uint16_t timer_id, uint16_t task_id);
extern void r_llm_ch_map_update_hack(void);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);

/* Keep the external memcpy call rather than expanding the five-byte copy. */
extern void *hci_memcpy(void *dst, const void *src, size_t len)
    __asm__("memcpy");

int hci_le_set_host_ch_class_cmd_handler(const uint8_t *channel_map,
                                        uint16_t opcode)
{
    uint8_t status;

    if (p_llm_env[35] != 0) {
        status = 12;
    } else {
        uint32_t count = 0;

        if ((channel_map[4] & 0xe0u) == 0 &&
            (uint8_t)((count = r_co_nb_good_le_channels(channel_map)) - 1u)
                <= 36u) {
            hci_memcpy(p_llm_env + 24, channel_map, 5);
            r_ke_timer_set(5, 0, 100);
            p_llm_env[35] = 1;
            r_ke_timer_clear(4, 0);
            r_llm_ch_map_update_hack();
            status = 0;
        } else {
            r_ble_log_internal_x1(UINT32_C(0x802e01c8), (count << 8) | 18u);
            status = 18;
        }
    }

    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
