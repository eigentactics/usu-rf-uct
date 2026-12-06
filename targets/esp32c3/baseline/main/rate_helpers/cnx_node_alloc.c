/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void cnx_bss_init(void *, void *);
extern void ic_del_key(uint8_t);
extern void *cnx_node_copy(void *, const void *, size_t) __asm__("memcpy");

struct net80211_node *cnx_node_alloc(const uint8_t *addr)
{
    struct net80211_vap *ap = net80211_ap_vap();
    const uint8_t limit = g_wifi_nvs->ap_max_conn;
    uint8_t index = 1;
    struct net80211_node **slot;

    for (;;) {
        if (index > limit)
            return NULL;

        slot = net80211_ap_node_slot(ap, index);
        if (*slot == NULL)
            break;

        index = (uint8_t)(index + 1u);
    }

    struct net80211_node *node = g_osi_funcs_p->_wifi_zalloc(sizeof *node);
    *slot = node;
    if (node == NULL)
        return NULL;

    cnx_bss_init(node, ap);

    /* SoftAP stations use key slots 8..22. */
    uint8_t key_index = (uint8_t)(index + 7u);
    node->key_index = key_index;
    if (g_ic.keys[key_index] != NULL) {
        ic_del_key(key_index);
        g_osi_funcs_p->_free(g_ic.keys[node->key_index]);
        g_ic.keys[node->key_index] = NULL;
    }

    cnx_node_copy((*slot)->macaddr, addr, sizeof node->macaddr);

    uint32_t old_bitmap = ap->node_bitmap;
    node->vap = ap;
    ap->node_bitmap = old_bitmap | (UINT32_C(1) << (index & 31u));

    return node;
}
