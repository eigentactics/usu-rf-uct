/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_monitor_parent_beacon_count;
extern uint16_t s_mesh_monitor_parent_cfg;
extern uint16_t mesh_w51_last_parent_layer_2;
extern uint8_t mesh_w51_monitor_count_1;

extern uint8_t *mesh_get_sub_ie(uint32_t, uint32_t, uint32_t, uint32_t);
extern void ieee80211_mesh_quick_get(const void *, unsigned, void *);
extern void ieee80211_mesh_quick_set(void *, unsigned, const void *);
extern void esp_mesh_map_change_beacon_interval(unsigned);
extern void wifi_mesh_event_post(unsigned, void *, size_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void mesh_post_parent_weak_rssi(unsigned, unsigned, uint32_t, unsigned);
extern void mesh_post_parent_assoc_ie(unsigned, unsigned, uint32_t);
extern int is_zero_addr(const void *);

extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");
extern int mesh_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t alias_u32 __attribute__((__may_alias__));

struct parent_event {
    uint32_t flags;
    uint8_t ie[16];
};

static uint8_t *appie_body(void)
{
    uint32_t base = *(const alias_u32 *)(const void *)esp_mesh_appie;
    return (uint8_t *)(uintptr_t)(base + 2u);
}

static unsigned get_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static void post_parent_change(struct parent_event *event, uint32_t flags,
                               const uint8_t *sub_ie, uint32_t kind)
{
    event->flags = flags;
    mesh_copy(event->ie, sub_ie, sizeof event->ie);
    event->ie[15] = (kind & ~UINT32_C(32)) == 16u;
    wifi_mesh_event_post(54, event, sizeof *event);
}

uint32_t esp_mesh_monitor_parent_ie(uint32_t kind, uint32_t addr_word,
                                    uint32_t parent_word, uint32_t rssi)
{
    if (parent_word == 0 || addr_word == 0)
        return UINT32_MAX;

    const uint8_t *parent = (const uint8_t *)(uintptr_t)parent_word;
    const uint8_t *addr = (const uint8_t *)(uintptr_t)addr_word;
    uint8_t old_flags = 0;
    uint8_t old_value = 0;
    int8_t old_rssi = -120;
    uint16_t old_interval = 0;
    uint16_t old_layer = 0;
    _Alignas(4) uint8_t old_root[6] = {0};
    struct parent_event event = {0};

    uint8_t *sub_ie = mesh_get_sub_ie(kind, addr_word, parent_word, rssi);
    uint8_t *body = appie_body();
    ieee80211_mesh_quick_get(body, 12, &old_rssi);

    uint32_t diff = (uint32_t)(int32_t)old_rssi - rssi;
    uint32_t magnitude = (diff >> 31) ? 0u - diff : diff;
    if ((int32_t)magnitude > 5) {
        sub_ie[4] = (uint8_t)rssi;
        ieee80211_mesh_quick_set(body, 12, &rssi);
    }

    ieee80211_mesh_quick_get(appie_body(), 14, &old_flags);
    uint8_t flags = parent[30];
    uint32_t changes = 0;

    if ((old_flags ^ flags) & 8u) {
        if (flags & 8u) {
            sub_ie[5] |= 8u;
            sub_ie[14] = 0;
            esp_mesh_map_change_beacon_interval(300);
        } else {
            sub_ie[5] &= (uint8_t)~8u;
        }
        changes = 16;
    }

    flags = parent[30];
    if ((old_flags ^ flags) & 64u) {
        sub_ie[5] = (uint8_t)((sub_ie[5] & ~64u) | (flags & 64u));
        changes |= 32u;
    }

    if (flags & 2u) {
        ieee80211_mesh_quick_get(appie_body(), 24, &old_value);
        uint8_t value = parent[50];
        if (old_value != value) {
            if (old_flags & 2u) {
                wifi_mesh_event_post(55, &event, sizeof event);
            } else {
                changes |= 4u;
                sub_ie[13] = value;
            }
        }
    } else if ((old_flags & 2u) && parent[7] != 0) {
        wifi_mesh_event_post(55, &event, sizeof event);
    }

    if (changes != 0) {
        if ((changes & 16u) && (sub_ie[5] & 8u))
            wifi_log(1, 32, 2, "%d<free>rootless", 0x159b);
        post_parent_change(&event, changes, sub_ie, kind);
    }

    unsigned layer = g_mesh_topology ? get_le16(parent + 60) : parent[15];
    if (kind == 128) {
        if (parent[7] == 0 || mesh_w51_last_parent_layer_2 != layer) {
            mesh_w51_monitor_count_1 = 0;
            mesh_w51_last_parent_layer_2 = (uint16_t)layer;
            return 0;
        }

        unsigned count = mesh_w51_monitor_count_1;
        if ((int32_t)count < (int32_t)g_mesh_monitor_parent_beacon_count) {
            mesh_w51_monitor_count_1 = (uint8_t)(count + 1u);
            return 0;
        }

        const unsigned char *cfg =
            (const unsigned char *)&s_mesh_monitor_parent_cfg;
        if (cfg[0] != 0)
            mesh_post_parent_weak_rssi(layer, parent[17], rssi, old_flags);
        else if (cfg[1] != 0)
            mesh_post_parent_assoc_ie(layer, parent[17], rssi);
    }

    unsigned next_layer = layer + 1u;
    changes = 0;
    if ((old_flags & 10u) == 0) {
        const uint8_t *root = parent + 31;
        if (!is_zero_addr(root) &&
            (layer != 1 || mesh_compare(addr, root, 6) == 0)) {
            ieee80211_mesh_quick_get(appie_body(), 15, old_root);
            if (mesh_compare(old_root, root, 6) != 0) {
                uint8_t high = parent[21];
                uint8_t low = parent[20];
                sub_ie[3] = high;
                sub_ie[2] = low;
                mesh_copy(sub_ie + 6, root, 6);
                uint8_t root_value = parent[37];
                changes = 8;
                sub_ie[0] = (uint8_t)next_layer;
                sub_ie[12] = root_value;
                sub_ie[1] = (uint8_t)(next_layer >> 8);
            }
        }

        body = appie_body();
        ieee80211_mesh_quick_get(body, 8, &old_interval);
        if (old_interval != get_le16(parent + 20))
            ieee80211_mesh_quick_set(body, 8, parent + 20);
    }

    body = appie_body();
    ieee80211_mesh_quick_get(body, 3, &old_layer);
    unsigned saved_layer = old_layer;
    if (saved_layer > 2) {
        uint16_t old_field = 0;
        ieee80211_mesh_quick_get(body, 10, &old_field);
        if (old_field != get_le16(parent + 24))
            ieee80211_mesh_quick_set(body, 10, parent + 24);
    }

    if (saved_layer != next_layer) {
        changes |= 1u;
        sub_ie[0] = (uint8_t)next_layer;
        sub_ie[1] = (uint8_t)(next_layer >> 8);
    }

    uint8_t old_tail = 0;
    ieee80211_mesh_quick_get(appie_body(), 21, &old_tail);
    uint8_t tail = parent[57];
    if (old_tail != tail) {
        changes |= 2u;
        sub_ie[14] = tail;
    }

    if (changes != 0)
        post_parent_change(&event, changes, sub_ie, kind);

    return 0;
}
