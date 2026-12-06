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

extern int esf_buf_alloc_default_handler(uint32_t);
extern void *esf_buf_alloc_dynamic(void *, uint32_t, const void *);

void *esf_buf_alloc(const void *src, uint32_t type, uint32_t len)
{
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
        int action = esf_buf_alloc_default_handler(type);
        if (action != 1 && action != 2)
            return NULL;
        dynamic = action == 1;
        break;
    }
    }

    struct esf_buf_list_desc *list = &g_eb_list_desc[type];
    if (dynamic)
        return esf_buf_alloc_dynamic(list, len, src);

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

    struct esf_buf *buf = list->free_head;
    if (buf == NULL) {
        g_lmac_cnt.eb[list->type].fail_fc++;
        g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
        return NULL;
    }

    list->free_head = buf->free_next;
    buf->free_next = NULL;
    g_lmac_cnt.eb[type].total_alloc++;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

    struct pp_lldesc *desc = buf->desc;
    uint16_t short_len = (uint16_t)len;
    buf->len = short_len;

    if (desc != NULL) {
        uint32_t headroom = list->headroom;
        desc->buf = buf->data + headroom;
        desc->ctrl = (desc->ctrl & ~PP_LLDESC_SIZE_MASK) |
                     ((short_len + headroom) & PP_LLDESC_SIZE_MASK);
    }

    if (src != NULL)
        memcpy(buf->desc->buf, src, len);

    buf->txdesc->word0 |= list->txdesc_init;
    buf->txdesc->word1 |= UINT32_C(15);

    return buf;
}
