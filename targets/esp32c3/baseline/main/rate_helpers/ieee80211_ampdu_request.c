/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int ieee80211_send_action(uint8_t *, uint32_t, uint32_t, void *);

/* The link must expose the original timer callback if it is object-local. */
extern void addba_timeout(void *);

static int32_t addba_dialog_token;

static uint16_t load_u16(const void *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const void *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u16(void *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

int ieee80211_ampdu_request(uint8_t *node, uint8_t tid)
{
    (void)*(volatile uint32_t *)(uintptr_t)0x60035000u;

    if (node == NULL) {
        wifi_log(1u, 2048u, 1u, "%s %d\n", "ieee80211_ht.c", 974);
        for (;;) {
        }
    }

    const unsigned tid_scaled = (unsigned)tid * 4u;
    uint8_t *slot = node + 580u + tid_scaled;
    uint8_t *state;
    memcpy(&state, slot, sizeof state);

    struct wifi_osi_funcs *osi = g_osi_funcs_p;
    if (state == NULL) {
        state = osi->_wifi_zalloc(120u);
        if (state == NULL)
            return 1;

        memcpy(state, &node, sizeof node);
        state[47] = tid;
        memcpy(slot, &state, sizeof state);
    }

    uint16_t flags = load_u16(state + 44);
    if ((flags & 8u) == 0)
        store_u16(state + 44, (uint16_t)(flags | 8u));

    const int32_t token = addba_dialog_token % 63 + 1;
    const uint16_t sequence = load_u16(node + 174u + 2u * tid);
    flags = load_u16(state + 44);
    const uint32_t node_flags = load_u32(node + 12);
    store_u16(state + 70, sequence);

    uint16_t params = (uint16_t)(0x1002u | (tid_scaled & 0x3cu));
    if ((node_flags & 0x80000u) != 0)
        params |= 1u;

    uint16_t action[5] = { (uint16_t)token, 0, params, 0, 0 };

    store_u16(state + 44, (uint16_t)((flags & 0xffefu) | 1u));
    store_u16(state + 74, (uint16_t)(params >> 6));
    state[48] = (uint8_t)token;

    void *timer = state + 4;
    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
    g_osi_funcs_p->_timer_setfn(timer, (void *)addba_timeout, state);

    const uint32_t delay = state[76] > 2u ? 10000u : 1000u;
    g_osi_funcs_p->_timer_arm(timer, delay, false);

    store_u16(state + 44, (uint16_t)(load_u16(state + 44) | 2u));
    const uint16_t start = load_u16(state + 70);
    addba_dialog_token = token;
    action[4] = (uint16_t)((uint32_t)start << 4);

    return ieee80211_send_action(node, 3u, 0u, action);
}
