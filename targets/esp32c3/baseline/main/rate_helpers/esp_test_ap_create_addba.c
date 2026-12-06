/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int ieee80211_ampdu_request(void *, uint8_t);
extern void *cnx_node_search(const uint8_t *);

static uint32_t load_u32(const void *address)
{
    uint32_t value;
    memcpy(&value, address, sizeof value);
    return value;
}

static uint16_t load_u16(const void *address)
{
    uint16_t value;
    memcpy(&value, address, sizeof value);
    return value;
}

int esp_test_ap_create_addba(const uint8_t *mac, uint32_t tid)
{
    if (load_u32(g_ic + 20) == 0)
        return -1;

    void *node = cnx_node_search(mac);
    if (node == NULL) {
        wifi_log(1u, 64u, 2u,
                 "(addba)not found child %02x:%02x:%02x:%02x:%02x:%02x, tid:%d",
                 (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                 (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5],
                 (unsigned)tid);
        return -1;
    }

    uintptr_t slot = (uintptr_t)node + (uintptr_t)((tid + 145u) * 4u);
    uintptr_t agreement = (uintptr_t)load_u32((const void *)slot);
    if (agreement != 0 &&
        (load_u16((const void *)(agreement + 44u)) & 4u) != 0)
        return 0;

    int status = ieee80211_ampdu_request(node, (uint8_t)tid);
    if (status != 0) {
        wifi_log(1u, 64u, 2u,
                 "(addba)child %02x:%02x:%02x:%02x:%02x:%02x, tid:%d, ret:%d",
                 (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                 (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5],
                 (unsigned)tid, status);
    }
    return 0;
}
