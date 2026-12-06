/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/cnx.h"

extern void **g_osi_funcs_p;
extern void *s_csa_timer_bss;
extern void wifi_log(int, int, int, const char *, ...);

/* Keep these as external calls rather than compiler builtins. */
extern void *rc_memset(void *, int, size_t) __asm__("memset");
extern void *rc_memmove(void *, const void *, size_t) __asm__("memmove");

typedef void *rc_pointer_word __attribute__((__may_alias__));
typedef void (*rc_free_fn)(void *);

static void rc_free_field(uint8_t *field)
{
    void *p = *(rc_pointer_word *)field;

    if (p != NULL) {
        rc_free_fn release = (rc_free_fn)g_osi_funcs_p[176 / 4];
        release(p);
    }
}

void cnx_remove_rc(uint8_t *rc)
{
    wifi_log(1, 4, 4, "remove %02x:%02x:%02x:%02x:%02x:%02x from rc list",
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 0],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 1],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 2],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 3],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 4],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 5]);

    if (s_csa_timer_bss == rc)
        s_csa_timer_bss = NULL;

    uint8_t *const count = NET80211_CNX_BYTES + NET80211_CNX_OFFSET(rc_count);
    uint8_t *const list = NET80211_CNX_BYTES + NET80211_CNX_OFFSET(rc);
    const unsigned initial_count = *count;

    for (unsigned i = 0; i < initial_count; ++i) {
        uint8_t *const slot = list + 4u * i;

        if (*(rc_pointer_word *)slot != rc)
            continue;

        rc_free_field(rc + offsetof(struct net80211_node, rsnxe_ie));
        rc_free_field(rc + offsetof(struct net80211_node, rsn_override_ie));
        rc_free_field(rc +
                      offsetof(struct net80211_node, rsn_override_2_ie));
        rc_memset(rc, 0, sizeof(struct net80211_node));

        *(rc_pointer_word *)slot = NULL;
        const uint8_t remaining = (uint8_t)(*count - 1);
        *count = remaining;

        const size_t bytes = remaining >= i ? 4u * (remaining - i) : 0;
        rc_memmove(slot, slot + 4, bytes);
        return;
    }
}
