/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

_Alignas(4) extern uint8_t esp_mesh_appie[64];

extern void ieee80211_mesh_quick_get(void *ie, unsigned field, void *out);
extern void ieee80211_mesh_quick_set(void *ie, unsigned field, void *value);
extern int mesh_candidate_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static void *mesh_candidate_ie(void)
{
    uint32_t base;
    __builtin_memcpy(&base, esp_mesh_appie, sizeof base);
    return (void *)(uintptr_t)(base + UINT32_C(2));
}

uint32_t esp_mesh_monitor_vote_candidate_rssi(uint32_t candidate_addr,
                                              uint32_t record_addr)
{
    if (candidate_addr == 0 || record_addr == 0)
        return UINT32_MAX;

    const uint8_t *candidate = (const uint8_t *)(uintptr_t)candidate_addr;
    const uint8_t *record = (const uint8_t *)(uintptr_t)record_addr;
    _Alignas(4) struct {
        uint8_t padding[2];
        uint8_t flags;
        uint8_t rssi;
        uint8_t addr[6];
    } scratch;

    void *ie = mesh_candidate_ie();
    scratch.flags = 0;
    for (size_t i = 0; i < sizeof scratch.addr; ++i)
        scratch.addr[i] = 0;

    ieee80211_mesh_quick_get(ie, 15, scratch.addr);
    if (mesh_candidate_memcmp(candidate, scratch.addr, sizeof scratch.addr) == 0) {
        ieee80211_mesh_quick_get(ie, 16, &scratch.rssi);
        uint8_t rssi = record[29];
        if (scratch.rssi != rssi) {
            scratch.rssi = rssi;
            ieee80211_mesh_quick_set(ie, 16, &scratch.rssi);
        }
    }

    ie = mesh_candidate_ie();
    ieee80211_mesh_quick_get(ie, 14, &scratch.flags);
    if ((scratch.flags & 4u) == 0)
        return UINT32_MAX;

    ieee80211_mesh_quick_get(ie, 17, scratch.addr);
    if (mesh_candidate_memcmp(candidate, scratch.addr, sizeof scratch.addr) == 0) {
        ieee80211_mesh_quick_get(ie, 18, &scratch.rssi);
        uint8_t rssi = record[29];
        if (scratch.rssi != rssi) {
            scratch.rssi = rssi;
            ieee80211_mesh_quick_set(ie, 18, &scratch.rssi);
        }
    }

    return 0;
}
