/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest_id,
                            uint16_t src_id, uint16_t param_len);
extern int32_t esp_ble_scan_channel_setting(uint8_t channel);
extern void r_hci_send_2_host(void *msg);

int hci_vs_ble_qa_set_scan_chan_cmd_handler(uint16_t opcode,
                                          const void *param,
                                          uint16_t src_id,
                                          uint16_t dest_id)
{
    (void)src_id;

    unsigned char *msg = r_ke_msg_alloc(0x1101, dest_id, 0xfd13, 2);
    msg[0] = 0;

    if (esp_ble_scan_channel_setting(*(const unsigned char *)param) != 0)
        msg[0] = 0x12;

    msg[1] = (unsigned char)opcode;
    r_hci_send_2_host(msg);
    return 0;
}
