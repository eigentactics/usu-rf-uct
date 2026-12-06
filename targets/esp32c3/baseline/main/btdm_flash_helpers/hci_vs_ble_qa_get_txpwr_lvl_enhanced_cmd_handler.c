/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_ke_msg_alloc(uint16_t message_id, uint16_t destination_id,
                            uint16_t source_id, uint16_t payload_length);
extern uint32_t ble_txpwr_get(uint8_t type, uint16_t handle);
extern void r_hci_send_2_host(void *payload);

int hci_vs_ble_qa_get_txpwr_lvl_enhanced_cmd_handler(
    uint16_t message_id, const void *parameters, uint16_t destination_id,
    uint16_t source_id)
{
    (void)destination_id;

    uint8_t *response = r_ke_msg_alloc(0x1101, source_id, 0xfd13, 6);
    response[1] = (uint8_t)message_id;
    response[0] = 0;

    const uint8_t *request = parameters;
    uint16_t handle = (uint16_t)(((uint16_t)request[2] << 8) | request[1]);
    uint32_t result = ble_txpwr_get(request[0], handle);

    response[2] = (uint8_t)result;
    response[3] = (uint8_t)(result >> 8);
    response[5] = (uint8_t)(result >> 24);
    response[4] = (uint8_t)(result >> 16);

    r_hci_send_2_host(response);
    return 0;
}
