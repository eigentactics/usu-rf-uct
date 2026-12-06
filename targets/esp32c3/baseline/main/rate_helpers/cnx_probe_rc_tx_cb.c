/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/node.h"

extern void *cnx_rc_search(const uint8_t *);
extern void cnx_rc_update_state_metric(void *, int, int);
extern void *cnx_get_next_rc(void);
extern void cnx_probe_rc(void *);
extern void cnx_traverse_rc_lis_done(uint32_t, void *);

void cnx_probe_rc_tx_cb(uint8_t *arg)
{
    uint8_t *desc;
    uint8_t *packet;
    uint8_t *frame;
    uint32_t flags;

    memcpy(&desc, arg + 44, sizeof desc);
    memcpy(&packet, arg + 4, sizeof packet);
    memcpy(&flags, desc, sizeof flags);
    memcpy(&frame, packet + 4, sizeof frame);

    unsigned int offset = (flags & UINT32_C(0x00040000)) ? 24u : 16u;
    uint8_t *rc = cnx_rc_search(frame + offset);

    if (rc != NULL) {
        if (desc[19] == 1u)
            rc[offsetof(struct net80211_node, rc_age)] = 5u;
        else
            cnx_rc_update_state_metric(rc, -3, 1);
    }

    void *next = cnx_get_next_rc();
    if (next != NULL)
        cnx_probe_rc(next);
    else
        cnx_traverse_rc_lis_done(0, NULL);
}
