/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_ext_put_be32(uint32_t value, uint8_t *dst);

void bt_mesh_create_proxy_solic_nonce(uint8_t *nonce, const uint8_t *pdu,
                                     uint32_t iv_index)
{
    nonce[1] = 0;
    nonce[0] = 4;
    nonce[2] = pdu[2];
    nonce[3] = pdu[3];
    nonce[4] = pdu[4];
    nonce[5] = pdu[5];

    uint8_t byte6 = pdu[6];
    nonce[7] = 0;
    nonce[8] = 0;
    nonce[6] = byte6;

    bt_mesh_ext_put_be32(iv_index, nonce + 9);
}
