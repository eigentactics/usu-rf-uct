/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_ke_msg_alloc(uint16_t msg_id, uint16_t dest_id,
                            uint16_t src_id, uint16_t param_len);
extern uint8_t lld_aux_ptr_thr_set(uint32_t threshold0, uint32_t threshold1);
extern void r_hci_send_2_host(void *param);

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

int hci_vs_ble_qa_set_aux_offset_threshold_cmd_handler(
    uint16_t msg_id, const void *param, uint16_t dest_id, uint16_t src_id)
{
    (void)dest_id;

    unsigned char *response = r_ke_msg_alloc(0x1101, src_id, 0xfd13, 2);
    const unsigned char *bytes = param;
    uint32_t threshold0 = load_le32(bytes);
    uint32_t threshold1 = load_le32(bytes + 4);

    response[0] = lld_aux_ptr_thr_set(threshold0, threshold1);
    response[1] = (unsigned char)msg_id;
    r_hci_send_2_host(response);

    return 0;
}
