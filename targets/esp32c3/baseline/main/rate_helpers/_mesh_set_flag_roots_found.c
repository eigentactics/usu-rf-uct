/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t esp_mesh_appie[64];

extern void *ieee80211_mesh_quick_get(void *, uint32_t, void *);
extern void *mesh_get_sub_ie(void *);
extern uint32_t ieee80211_mesh_quick_set(void *, uint32_t, void *);
extern void wifi_mesh_event_post(uint32_t, const void *, size_t);

typedef uint32_t appie_word_t __attribute__((__may_alias__));

static void *mesh_appie_body(void)
{
    uint32_t address = *(const appie_word_t *)(const void *)esp_mesh_appie;
    return (void *)(uintptr_t)(address + UINT32_C(2));
}

uint32_t _mesh_set_flag_roots_found(void *found, void *unused1,
                                    void *unused2, void *unused3)
{
    struct {
        uint8_t reserved[2];
        uint8_t appie_flags;
        uint8_t event_enabled;
        struct {
            uint32_t type;
            uint8_t sub_ie[16];
        } event;
    } local;

    (void)unused1;
    (void)unused2;
    (void)unused3;

    local.appie_flags = 0;
    local.event.type = 0;
    for (size_t i = 0; i < sizeof local.event.sub_ie; ++i)
        local.event.sub_ie[i] = 0;

    void *ie = ieee80211_mesh_quick_get(mesh_appie_body(), 14,
                                       &local.appie_flags);
    uint8_t *sub_ie = mesh_get_sub_ie(ie);
    uint8_t appie_flags = local.appie_flags;
    volatile uint8_t *sub_flags = sub_ie + 5;
    uint8_t flags = *sub_flags;

    if (found != NULL) {
        if ((appie_flags & 0x20u) == 0)
            *sub_flags = (uint8_t)(flags | 0x20u);
    } else if ((appie_flags & 0x20u) != 0) {
        *sub_flags = (uint8_t)(flags & ~0x20u);
    }

    if (*sub_flags == appie_flags)
        return (uint32_t)(uintptr_t)sub_ie;

    local.event_enabled = 0;
    ieee80211_mesh_quick_get(mesh_appie_body(), 0, &local.event_enabled);
    if (local.event_enabled != 0) {
        local.event.type = 64;
        memcpy(local.event.sub_ie, sub_ie, sizeof local.event.sub_ie);
        local.event.sub_ie[15] = 0;
        wifi_mesh_event_post(54, &local.event, sizeof local.event);
    }

    return ieee80211_mesh_quick_set(mesh_appie_body(), 14, sub_ie + 5);
}
