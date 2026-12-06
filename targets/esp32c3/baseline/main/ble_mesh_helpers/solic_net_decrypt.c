/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple;

extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern uint16_t bt_mesh_ext_sub_get_net_idx(const void *sub);
extern void bt_mesh_ext_buf_simple_reset(struct net_buf_simple *buf);
extern void *bt_mesh_ext_buf_simple_add(struct net_buf_simple *buf, size_t len);
extern int bt_mesh_ext_net_obfuscate(uint8_t *data, uint32_t iv_index,
                                     const uint8_t *key);
extern uint16_t bt_mesh_ext_get_be16(const uint8_t *data);
extern void bt_mesh_ext_net_rx_set_addr(void *rx, uint16_t addr);
extern uint16_t bt_mesh_ext_net_rx_get_addr(const void *rx);
extern int bt_mesh_ext_net_decrypt(const uint8_t *key,
                                   struct net_buf_simple *buf,
                                   uint32_t iv_index, int arg3, int arg4);

static uint8_t *solic_buf_data(struct net_buf_simple *buf)
{
    /* On the pinned ABI, the first member at offset zero is the data pointer. */
    return *(uint8_t **)(void *)buf;
}

int solic_net_decrypt(const void *sub, const uint8_t *enc_key,
                      const uint8_t *privacy_key, const uint8_t *pdu,
                      size_t len, void *rx, struct net_buf_simple *buf)
{
    bt_mesh_lib_log_debug("SolicNetDecrypt");

    unsigned int header = pdu[0];
    uint16_t net_idx = bt_mesh_ext_sub_get_net_idx(sub);
    bt_mesh_lib_log_debug("IVI %u NID 0x%02x NetIdx 0x%04x", header >> 7,
                          header & 0x7fu, (unsigned int)net_idx);

    bt_mesh_ext_buf_simple_reset(buf);
    void *dst = bt_mesh_ext_buf_simple_add(buf, len);
    memcpy(dst, pdu, len);

    if (bt_mesh_ext_net_obfuscate(solic_buf_data(buf), 0, privacy_key) != 0)
        return -2;

    uint16_t addr = bt_mesh_ext_get_be16(solic_buf_data(buf) + 5);
    bt_mesh_ext_net_rx_set_addr(rx, addr);
    addr = bt_mesh_ext_net_rx_get_addr(rx);

    /* The original branches if the low 16 bits, interpreted as signed, are <= 0. */
    if (addr == 0 || addr >= 0x8000u) {
        bt_mesh_lib_log_warn("Invalid SSRC 0x%04x in Solic PDU", (unsigned int)addr);
        return -77;
    }

    bt_mesh_lib_log_debug("SSRC 0x%04x", (unsigned int)addr);
    return bt_mesh_ext_net_decrypt(enc_key, buf, 0, 1, 1);
}
