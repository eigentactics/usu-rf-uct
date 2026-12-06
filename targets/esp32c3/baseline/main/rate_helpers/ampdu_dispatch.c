/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/funcs.h"
#include "net80211/ic.h"
#include "net80211/node.h"

/* Keep the unsized byte view used by the retail-like -Os schedule. */
extern uint8_t ampdu_dispatch_ic_bytes[] __asm__("g_ic");
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void sta_input(void *, void *, uint32_t, uint32_t);

typedef void (*input_fn)(void *, void *, uint32_t, uint32_t, void *);

#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define EBUF_ADDR(buffer, member) \
    ((buffer) + offsetof(struct net80211_ebuf, member))

static void *load_pointer(const uint8_t *address)
{
    void *value;
    memcpy(&value, address, sizeof value);
    return value;
}

void ampdu_dispatch(uint8_t *state, uint8_t *buffer)
{
    void *context = state != NULL
                        ? load_pointer(NODE_ADDR(state, vap))
                        : NULL;

    if (context == NULL) {
        wifi_log(1u, 2048u, 1u, "%s %d\n", "ieee80211_ht.c", 1291);
        for (;;) {
        }
    }

    void *descriptor = load_pointer(EBUF_ADDR(buffer, ctrl));
    uint32_t flags;
    memcpy(&flags, descriptor, sizeof flags);
    flags |= UINT32_C(0x20);
    memcpy(descriptor, &flags, sizeof flags);

    if (context == load_pointer(
                       ampdu_dispatch_ic_bytes +
                       NET80211_IC_OFFSET(sta_vif))) {
        sta_input(context, buffer, 0u, 0u);
    } else {
        input_fn input = (input_fn)net80211_funcs->hostap_input;
        input(context, buffer, 0u, 0u, state);
    }
}

#undef EBUF_ADDR
#undef NODE_ADDR
