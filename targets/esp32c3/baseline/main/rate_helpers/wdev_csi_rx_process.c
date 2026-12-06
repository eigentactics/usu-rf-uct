/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "pp/wdev.h"
#include "net80211/osi_funcs.h"

extern void (*g_wdev_csi_rx)(void *, void *);
extern void *g_wdev_csi_rx_ctx;

static void csi_store_le16(uint8_t *dst, uint32_t value)
{
    dst[0] = (uint8_t)value;
    dst[1] = (uint8_t)(value >> 8);
}

static void csi_store_le32(uint8_t *dst, uint32_t value)
{
    dst[0] = (uint8_t)value;
    dst[1] = (uint8_t)(value >> 8);
    dst[2] = (uint8_t)(value >> 16);
    dst[3] = (uint8_t)(value >> 24);
}

void wdev_csi_rx_process(void *csi_data, uint32_t csi_len,
                         uint32_t rx_ctrl_addr, uint32_t frame_addr,
                         uint32_t frame_len, uint32_t rx_kind)
{
    if (rx_kind == 3u || g_wdev_csi_rx == NULL)
        return;

    uint8_t *info = g_osi_funcs_p->_wifi_malloc(84);
    if (info == NULL)
        return;

    uint8_t *rx_ctrl = (uint8_t *)(uintptr_t)rx_ctrl_addr;
    const uint8_t *frame = (const uint8_t *)(uintptr_t)frame_addr;

    /* Keep these as external calls even when built-ins are enabled. */
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
    if (frame_len > 15u) {
        copy_bytes(info + 48, frame + 10, 6);
    } else {
        void *(*volatile fill_bytes)(void *, int, size_t) = memset;
        fill_bytes(info + 48, 0, 6);
    }
    copy_bytes(info + 54, frame + 4, 6);

    uint32_t ctrl_hi = wDevCtrl.second_channel;
    uint32_t ctrl_lo = wDevCtrl.channel;
    rx_ctrl[10] = (uint8_t)((ctrl_hi << 4) | (ctrl_lo & 15u));
    copy_bytes(info, rx_ctrl, 48);

    info[60] = (uint8_t)(rx_kind == 1u);
    csi_store_le32(info + 64, (uint32_t)(uintptr_t)csi_data);
    csi_store_le16(info + 68, csi_len);
    csi_store_le32(info + 72, frame_addr);
    csi_store_le32(info + 76, frame_addr + 24u);
    csi_store_le16(info + 80, frame_len);

    if ((frame[0] & 12u) == 4u) {
        csi_store_le16(info + 82, UINT16_MAX);
    } else {
        uint8_t status = rx_ctrl[47];
        if (status == 0u || status == 198u || status == 245u) {
            uint32_t seq_ctrl = (uint32_t)frame[22] |
                                ((uint32_t)frame[23] << 8);
            csi_store_le16(info + 82, seq_ctrl >> 4);
        }
    }

    g_wdev_csi_rx(g_wdev_csi_rx_ctx, info);
    g_osi_funcs_p->_free(info);
}
