/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/cnx.h"

extern void *s_csa_timer_bss;
extern void **g_osi_funcs_p;
extern void wifi_log(int, int, int, const char *, ...);

/* Preserve the external memset call rather than expanding it inline. */
extern void *rc_memset(void *, int, size_t) __asm__("memset");

typedef void *rc_ptr_t __attribute__((__may_alias__));
typedef void (*rc_free_fn)(void *);

void cnx_remove_all_rc(void)
{
    volatile uint8_t *count = NET80211_CNX_BYTES + NET80211_CNX_OFFSET(rc_count);

    wifi_log(1, 4, 4, "clear rc list");

    if (s_csa_timer_bss != NULL)
        s_csa_timer_bss = NULL;

    for (unsigned i = 0; i < *count; ++i) {
        volatile rc_ptr_t *slot = (volatile rc_ptr_t *)(
            NET80211_CNX_BYTES + NET80211_CNX_OFFSET(rc) + 4u * i);
        uint8_t *rc = *slot;
        void *resource = *(volatile rc_ptr_t *)(
            rc + offsetof(struct net80211_node, rsnxe_ie));

        if (resource != NULL)
            ((rc_free_fn)g_osi_funcs_p[176u / 4u])(resource);

        rc = *slot;
        resource = *(volatile rc_ptr_t *)(
            rc + offsetof(struct net80211_node, rsn_override_ie));
        if (resource != NULL) {
            ((rc_free_fn)g_osi_funcs_p[176u / 4u])(resource);
            rc = *slot;
            *(volatile rc_ptr_t *)(
                rc + offsetof(struct net80211_node, rsn_override_ie)) = NULL;
        }

        rc = *slot;
        resource = *(volatile rc_ptr_t *)(
            rc + offsetof(struct net80211_node, rsn_override_2_ie));
        if (resource != NULL) {
            ((rc_free_fn)g_osi_funcs_p[176u / 4u])(resource);
            rc = *slot;
            *(volatile rc_ptr_t *)(
                rc + offsetof(struct net80211_node, rsn_override_2_ie)) = NULL;
        }

        rc_memset(*slot, 0, sizeof(struct net80211_node));
        *slot = NULL;
    }

    *count = 0;
}
