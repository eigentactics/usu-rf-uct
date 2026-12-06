/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest_id,
                            uint16_t src_id, uint16_t param_len);
extern uint8_t ble_ll_scan_upperlimit_setting(uint16_t upper_limit);
extern void r_hci_send_2_host(void *msg);

int hci_vs_ble_qa_set_scan_backoff_upperlimit_cmd_handler(
    uint16_t opcode, const void *param, uint16_t dest_id, uint16_t src_id)
{
    (void)dest_id;

    void *msg = r_ke_msg_alloc(0x1101, src_id, 0xfd13, 2);
    const volatile uint8_t *bytes = param;
    uint16_t high = bytes[1];
    uint16_t low = bytes[0];
    uint16_t upper_limit = (uint16_t)(low | (high << 8));
    uint8_t status = ble_ll_scan_upperlimit_setting(upper_limit);

    volatile uint8_t *reply = msg;
    reply[0] = status;
    reply[1] = (uint8_t)opcode;
    r_hci_send_2_host(msg);
    return 0;
}
