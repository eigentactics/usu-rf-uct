/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/osi_funcs.h"
#include "pp/wdev.h"

/* The implementation consumes pp_post's RV32 return value in a0. */
extern uint32_t pp_post(uint32_t, uint32_t);

static uint32_t load_le32(const void *src)
{
    const unsigned char *p = src;
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

void wDev_SnifferRxAmpdu(void *arg, uint32_t unused1, uint32_t unused2)
{
    (void)unused1;
    (void)unused2;

    if ((load_le32(&wDevCtrl.promis_filter) &
         (WDEV_PROMIS_FILTER_DATA | WDEV_PROMIS_FILTER_DATA_AMPDU)) == 0)
        return;

    const unsigned char *descriptor =
        (const unsigned char *)(uintptr_t)
        load_le32((const unsigned char *)arg + 4);
    const unsigned char *frame =
        (const unsigned char *)(uintptr_t)load_le32(descriptor + offsetof(struct pp_lldesc, buf));

    uint32_t *message = g_osi_funcs_p->_wifi_malloc(8);
    /* The wifi_pkt_rx_ctrl_t header and the frame (sig_len bytes). */
    uint32_t length = (load_le32(frame + offsetof(struct wdev_rx_ctrl, sig_len_state)) &
                       WDEV_RX_CTRL_SIG_LEN_MASK) + sizeof(struct wdev_rx_ctrl);
    if (message == NULL)
        return;

    void *copy = g_osi_funcs_p->_wifi_malloc(length);
    if (copy != NULL) {
        memcpy(copy, frame, length);
        message[0] = 2;
        message[1] = (uint32_t)(uintptr_t)copy;

        if (pp_post(13, (uint32_t)(uintptr_t)message) != 1u)
            return;

        g_osi_funcs_p->_free(copy);
    }

    g_osi_funcs_p->_free(message);
}
