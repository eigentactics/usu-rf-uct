/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern uint8_t esp_mesh_quick_funcs[];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int cnx_node_is_existing(void *);
extern void pwrsave_flushq(void *, uint32_t);
extern int ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern void cnx_node_leave(void *);

/* Keep the aligned word and halfword accesses of the RV32 original. */
typedef uint32_t word_at_offset __attribute__((__may_alias__));
typedef uint16_t half_at_offset __attribute__((__may_alias__));

static inline uint32_t load_word(const uint8_t *p)
{
    return *(const word_at_offset *)p;
}

static inline uint16_t load_half(const uint8_t *p)
{
    return *(const half_at_offset *)p;
}

static inline void store_half(uint8_t *p, uint16_t value)
{
    *(half_at_offset *)p = value;
}

/*
 * The disassembly identifies the three log formats by relocation but does
 * not include their contents. The literals below are substitutes; the log
 * call sites, fixed arguments, and variadic argument order are preserved.
 */
void hostap_handle_timer_process(struct net80211_node *node)
{
    const uint8_t *node_bytes = (const uint8_t *)node;
    const uint8_t *ap =
        (const uint8_t *)(uintptr_t)load_word(
            NET80211_IC_BYTES + NET80211_IC_OFFSET(ap_vif));

    if (node == 0) {
        wifi_log(1, 0x800, 1, "%s %d\n",
                 "ieee80211_hostap.c", 705);
        for (;;) {
        }
    }

    if (cnx_node_is_existing(node) == 0) {
        wifi_log(1, 0x10004, 2, "inactive timer, bss(%p) is removed", (void *)node);
        return;
    }

    if (node->disconnect_pending != 0) {
        pwrsave_flushq(node, 0);
        return;
    }

    uint32_t now = *(volatile const uint32_t *)(uintptr_t)0x60035000u;
    uint32_t elapsed =
        now - load_word(node_bytes + offsetof(struct net80211_node,
                                               last_rx_time));
    uint32_t elapsed_ms = elapsed / 1000u;
    uint32_t timeout =
        load_half(ap + offsetof(struct net80211_vap, inactive_time));

    if ((load_word(node_bytes + offsetof(struct net80211_node, flags)) &
         NET80211_NODE_F_CONNECTED) != 0) {
        uint32_t interval =
            load_half(node_bytes + offsetof(struct net80211_node,
                                             max_idle_period));
        if (interval != 0 &&
            ap[offsetof(struct net80211_vap, max_idle_enable)] != 0)
            timeout = (interval << 10) / 1000u;
    }

    if (load_word(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0) {
        typedef uint32_t (*get_timeout_sec_fn)(void);
        get_timeout_sec_fn get_timeout_sec =
            (get_timeout_sec_fn)(uintptr_t)load_word(esp_mesh_quick_funcs + 40);
        timeout = get_timeout_sec();
    }

    if (elapsed_ms >= timeout * 1000u) {
        wifi_log(1, 0x10004, 2,
                 "inactive timer: now=%x last_rx_time=%x diff=%x, aid[%d]%02x:%02x:%02x:%02x:%02x:%02x leave",
                 (unsigned)now,
                 (unsigned)load_word(node_bytes +
                                     offsetof(struct net80211_node,
                                              last_rx_time)),
                 (unsigned)elapsed_ms,
                 (unsigned)(load_half(node_bytes +
                                      offsetof(struct net80211_node,
                                               associd)) &
                            0x3fffu),
                 (unsigned)node->macaddr[0], (unsigned)node->macaddr[1],
                 (unsigned)node->macaddr[2], (unsigned)node->macaddr[3],
                 (unsigned)node->macaddr[4], (unsigned)node->macaddr[5]);

        pwrsave_flushq(node, 1);
        int disassoc = ieee80211_send_mgmt(node, 160, 4);
        int deauth = ieee80211_send_mgmt(node, 192, 2);
        store_half((uint8_t *)node +
                       offsetof(struct net80211_node, leave_reason),
                   4);
        if (disassoc != 0 && deauth != 0)
            cnx_node_leave(node);
        pwrsave_flushq(node, 0);
        return;
    }

    if (load_word(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0) {
        pwrsave_flushq(node, 0x4e2000u);
        return;
    }

    if ((load_word(node_bytes + offsetof(struct net80211_node, flags)) &
         NET80211_NODE_F_CONNECTED) == 0 &&
        elapsed >= 15000000u) {
        pwrsave_flushq(node, 1);
        int deauth = ieee80211_send_mgmt(node, 192, 2);
        store_half((uint8_t *)node +
                       offsetof(struct net80211_node, leave_reason),
                   2);
        if (deauth != 0)
            cnx_node_leave(node);
        pwrsave_flushq(node, 0);
        return;
    }

    pwrsave_flushq(node, 0x0fa000u);
}
