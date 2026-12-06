/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "net80211/osi_funcs.h"
#include "pp/esf_buf.h"
#include "pp/lmac.h"
#include "core/wifi_menuconfig.h"

extern void *g_wifi_global_lock;
extern int esf_buf_recycle_default_handler(uint32_t);

void esf_buf_recycle(void *buffer)
{
    if (buffer == NULL)
        return;

    struct esf_buf *buf = buffer;
    uint32_t type = buf->type;
    int dynamic;

    switch (type) {
    case ESF_BUF_TYPE_TX:
        dynamic = g_wifi_menuconfig.tx_buf_type != 0;
        break;
    case ESF_BUF_TYPE_RX_MGMT:
        dynamic = g_wifi_menuconfig.rx_mgmt_buf_type != 0;
        break;
    case 2:
    case ESF_BUF_TYPE_MGMT_SHORT:
    case 4:
    case ESF_BUF_TYPE_RX_DATA:
        dynamic = 1;
        break;
    case ESF_BUF_TYPE_HDR_ONLY:
    case 6:
    case ESF_BUF_TYPE_TX_CACHE:
    case ESF_BUF_TYPE_TX_FG:
        dynamic = 0;
        break;
    default: {
        int action = esf_buf_recycle_default_handler(type);
        if (action != 1 && action != 2)
            return;
        dynamic = action == 1;
        break;
    }
    }

    struct esf_buf_list_desc *list = &g_eb_list_desc[type];

    if (dynamic) {
        g_osi_funcs_p->_free(buffer);

        if (list->max == 0)
            return;

        g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
        if (list->alloc != 0)
            list->alloc--;
    } else {
        memset(buf->txdesc, 0, sizeof *buf->txdesc);
        buf->hdr_len = 0;
        g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

        buf->free_next = list->free_head;
        list->free_head = buf;
    }

    g_lmac_cnt.eb[type].total_free++;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
}
