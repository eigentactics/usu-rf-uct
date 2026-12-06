/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest_id,
                            uint16_t src_id, uint16_t param_len);
extern void esp_ble_qa_set_scan_perfer_addr(const void *params);
extern void r_hci_send_2_host(void *msg);

int hci_vs_ble_qa_set_scan_prefer_addr_cmd_handler(
    uint16_t msgid, const void *params, uint16_t dest_id, uint16_t src_id)
{
    (void)dest_id;

    volatile uint8_t *reply = r_ke_msg_alloc(0x1101, src_id, 0xfd13, 2);

    esp_ble_qa_set_scan_perfer_addr(params);
    reply[1] = (uint8_t)msgid;
    reply[0] = 0;
    r_hci_send_2_host((void *)reply);

    return 0;
}
