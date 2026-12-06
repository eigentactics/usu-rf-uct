/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t r_llm_update_duplicate_scan_exceptional_list(
    uint8_t operation, uint32_t type, const uint8_t *data);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest_id,
                            uint16_t src_id, uint16_t param_len);
extern void r_hci_send_2_host(void *param);

/* Keep the external memcpy call even when the length is zero. */
extern void *copy_to_event(void *dest, const void *src, size_t len)
    __asm__("memcpy");

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

int f_hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler(
    uint16_t msg_id, const void *param, uint16_t dest_id, uint16_t src_id)
{
    (void)msg_id;
    (void)dest_id;

    const uint8_t *cmd = param;
    const uint8_t *data = cmd + 8;
    uint8_t status = r_llm_update_duplicate_scan_exceptional_list(
        cmd[0], load_le32(cmd + 4), data);

    uint8_t *event = r_ke_msg_alloc(0x1101, src_id, 0xfd08, 12);
    event[0] = status;

    uint8_t operation = cmd[0];
    event[1] = operation;

    uint32_t type = load_le32(cmd + 4);
    uint8_t len = type == 0 ? 6 : type == 1 ? 4 : 0;
    if (operation == 2)
        len = 0;

    event[2] = len;
    event[3] = 0;
    event[4] = 0;
    event[5] = 0;
    copy_to_event(event + 6, data, len);
    r_hci_send_2_host(event);
    return 0;
}
