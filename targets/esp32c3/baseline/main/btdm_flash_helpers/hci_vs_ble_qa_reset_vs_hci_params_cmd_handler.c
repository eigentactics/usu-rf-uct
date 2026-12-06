/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest_id,
                           uint16_t src_id, uint16_t param_len);
extern void esp_ble_internal_test_reset(void);
extern void r_hci_send_2_host(void *param);

int hci_vs_ble_qa_reset_vs_hci_params_cmd_handler(uint8_t value,
                                                const void *params,
                                                uint16_t dest_id,
                                                uint16_t src_id)
{
    (void)params;
    (void)dest_id;

    volatile uint8_t *event = r_ke_msg_alloc(0x1101, src_id, 0xfd13, 2);
    esp_ble_internal_test_reset();
    event[1] = value;
    event[0] = 0;
    r_hci_send_2_host((void *)event);
    return 0;
}
