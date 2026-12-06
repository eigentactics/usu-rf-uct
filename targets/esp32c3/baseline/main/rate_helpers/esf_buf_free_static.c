/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/osi_funcs.h"
#include "pp/esf_buf.h"

extern void *g_wifi_global_lock;

void esf_buf_free_static(int index)
{
    if (index > 10)
        return;

    struct esf_buf_list_desc *list = &g_eb_list_desc[index];
    list->alloc = 0;

    for (;;) {
        g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

        struct esf_buf *buf = list->free_head;
        if (buf == NULL) {
            g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
            return;
        }

        list->free_head = buf->free_next;
        buf->free_next = NULL;
        g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

        if (index == ESF_BUF_TYPE_HDR_ONLY) {
            /* Keep both library calls; the eb_space headers are not heap. */
            void *(*volatile clear)(void *, int, size_t) = memset;
            clear(buf->txdesc, 0, sizeof *buf->txdesc);
            clear(buf, 0, sizeof *buf);
        } else {
            g_osi_funcs_p->_free(buf);
        }
    }
}
