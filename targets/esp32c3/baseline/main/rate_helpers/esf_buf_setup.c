/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/esf_buf.h"
#include "core/wifi_menuconfig.h"

extern struct esf_buf eb_space[4];
extern struct esf_txdesc eb_txdesc_space[4];

extern void wifi_log(int, int, int, const char *, ...);
extern int esf_buf_setup_static(uint32_t, uint32_t, uint32_t);
extern int config_is_cache_tx_buf_enabled(void);
extern void esf_buf_recycle(void *);
extern void esf_buf_setdown(void);

/* Static pools hold 1600-byte blocks including the pool's headroom. */
#define ESF_BUF_STATIC_BLOCK 1600u

int esf_buf_setup(uint32_t static_tx_num)
{
    uint32_t mode;
    uint32_t count;
    int rc;

    memset(eb_txdesc_space, 0, sizeof eb_txdesc_space);
    memset(eb_space, 0, sizeof eb_space);

    count = (uint16_t)g_wifi_menuconfig.dynamic_rx_buf_num;
    if (count == 0)
        count = 64;
    g_eb_list_desc[ESF_BUF_TYPE_RX_DATA].max = (uint16_t)count;
    wifi_log(6, 1, 3, "Init data frame dynamic rx buffer num: %d", (unsigned)count);

    mode = (uint32_t)g_wifi_menuconfig.rx_mgmt_buf_type;
    count = (uint16_t)g_wifi_menuconfig.rx_mgmt_buf_num;
    if (count == 0)
        count = 10;
    g_eb_list_desc[ESF_BUF_TYPE_RX_MGMT].max = (uint16_t)count;

    if (mode == 0) {
        rc = esf_buf_setup_static(ESF_BUF_TYPE_RX_MGMT, count, 500);
        if (rc != 0)
            goto fail;

        count = g_eb_list_desc[ESF_BUF_TYPE_RX_MGMT].max;
        wifi_log(6, 1, 3, "Init static rx mgmt buffer num: %d",
                 (unsigned)count);
    } else {
        wifi_log(6, 1, 3, "Init dynamic rx mgmt buffer num: %d",
                 (unsigned)count);
    }

    count = (uint16_t)g_wifi_menuconfig.mgmt_sbuf_num;
    if (count == 0)
        count = 32;
    g_eb_list_desc[ESF_BUF_TYPE_MGMT_SHORT].max = (uint16_t)count;
    wifi_log(6, 1, 3, "Init management short buffer num: %d", (unsigned)count);

    if (g_wifi_menuconfig.tx_buf_type == 0) {
        count = (uint16_t)g_wifi_menuconfig.static_tx_buf_num;
        if (count == 0)
            count = 32;
        g_eb_list_desc[ESF_BUF_TYPE_TX].max = (uint16_t)count;

        rc = esf_buf_setup_static(ESF_BUF_TYPE_TX, static_tx_num,
                                  ESF_BUF_STATIC_BLOCK -
                                  g_eb_list_desc[ESF_BUF_TYPE_TX].headroom);
        if (rc != 0)
            goto fail;

        wifi_log(6, 1, 3, "Init static tx buffer num: %d", (unsigned)static_tx_num);
    } else {
        count = (uint16_t)g_wifi_menuconfig.dynamic_tx_buf_num;
        if (count == 0)
            count = 32;
        g_eb_list_desc[ESF_BUF_TYPE_TX].max = (uint16_t)count;
        wifi_log(6, 1, 3, "Init dynamic tx buffer num: %d", (unsigned)count);
    }

    if (config_is_cache_tx_buf_enabled() != 0) {
        count = (uint32_t)g_wifi_menuconfig.cache_tx_buf_num;
        rc = esf_buf_setup_static(ESF_BUF_TYPE_TX_CACHE, count,
                                  ESF_BUF_STATIC_BLOCK -
                                  g_eb_list_desc[ESF_BUF_TYPE_TX_CACHE].headroom);
        if (rc != 0)
            goto fail;

        count = (uint32_t)g_wifi_menuconfig.cache_tx_buf_num;
        wifi_log(6, 1, 3, "Init tx cache buffer num: %d", (unsigned)count);
    }

    g_eb_list_desc[ESF_BUF_TYPE_TX_FG].max = 2;
    rc = esf_buf_setup_static(ESF_BUF_TYPE_TX_FG, 2, 600);
    if (rc != 0)
        goto fail;

    wifi_log(6, 1, 3, "Init static tx FG buffer num: %d", 2u);

    for (size_t i = 0; i < 4; ++i) {
        struct esf_buf *buf = &eb_space[i];

        buf->txdesc = &eb_txdesc_space[i];
        buf->type = ESF_BUF_TYPE_HDR_ONLY;
        esf_buf_recycle(buf);
    }

    return rc;

fail:
    esf_buf_setdown();
    return rc;
}
