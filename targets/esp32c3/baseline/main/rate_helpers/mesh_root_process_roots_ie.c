/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint8_t mesh_w51_post_event_time_7[8];
extern uint32_t s_mesh_conflict_roots;
extern void **g_osi_funcs_p;

extern void ieee80211_mesh_quick_get(const void *, uint32_t, void *);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void wifi_mesh_event_post(uint32_t, const void *, size_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

extern uint32_t mesh_is_new_found_conflict_root(
    const uint8_t *, uint32_t *, uint32_t, const char *);
extern uint32_t esp_mesh_get_conflict_root_state(
    const uint8_t *, uint32_t *, uint32_t, const char *);
extern void esp_mesh_update_conflict_root(
    const uint8_t *, uint32_t, uint32_t, const char *);
extern uint32_t esp_mesh_find_conflict_root(
    const uint8_t *, uint32_t, const char *);
extern void esp_mesh_remove_conflict_root(
    const uint8_t *, uint32_t, const char *);

extern int mesh_roots_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *mesh_roots_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint32_t roots_word __attribute__((__may_alias__));
typedef uint64_t (*roots_clock_fn)(void);

static uint64_t roots_clock(void)
{
    return ((roots_clock_fn)g_osi_funcs_p[264 / 4])();
}

static const void *roots_appie_payload(void)
{
    uint32_t address = *(const volatile roots_word *)(const void *)esp_mesh_appie;
    return (const void *)(uintptr_t)(address + 2u);
}

uint32_t mesh_root_process_roots_ie(uint32_t type, uint32_t ie_address,
                                   uint32_t input_present)
{
    static const char announce[] = "recv announce";
    static const char yield[] = "recv yield";
    static const char gone[] = "recv gone";
    static const char unknown[] = "%d<warning>unknown root IE type:%d";
    uint8_t quick_flag = 0xa5;

    ieee80211_mesh_quick_get(roots_appie_payload(), 0, &quick_flag);
    if (quick_flag != 1 || ie_address == 0 || input_present == 0)
        return UINT32_MAX;

    uint32_t index = UINT32_MAX;
    uint16_t quick_field = 0;
    _Alignas(4) uint8_t mac[6] = {0};
    _Alignas(4) uint8_t payload[12] = {0};
    const uint8_t *ie = (const uint8_t *)(uintptr_t)ie_address;
    uint32_t event_index;

    wifi_get_macaddr(1, mac);

    switch (type) {
    case 0:
        if (mesh_roots_memcmp(mac, ie + 4, 6) == 0)
            return 0;

        if (mesh_is_new_found_conflict_root(ie, &index, 4066, announce) == 0) {
            uint32_t state =
                esp_mesh_get_conflict_root_state(ie, &index, 4069, announce);
            if (state != 3) {
                esp_mesh_update_conflict_root(ie, index, 4096, announce);
                return 0;
            }
            esp_mesh_update_conflict_root(ie, index, 4073, announce);
        }
        event_index = index;
        break;

    case 1:
        if (mesh_roots_memcmp(mac, ie + 4, 6) == 0) {
            volatile roots_word *last =
                (volatile roots_word *)(void *)mesh_w51_post_event_time_7;

            ieee80211_mesh_quick_get(roots_appie_payload(), 8, &quick_field);

            uint64_t first = roots_clock();
            uint32_t first_hi = (uint32_t)(first >> 32);
            uint32_t last_hi = last[1];
            int earlier =
                (first_hi ^ UINT32_C(0x80000000)) <
                (last_hi ^ UINT32_C(0x80000000));
            if (first_hi == last_hi)
                earlier = (uint32_t)first < last[0];

            uint64_t now = roots_clock();
            uint32_t lo = last[0];
            uint32_t hi = last[1];
            uint64_t previous = ((uint64_t)hi << 32) | lo;
            /* Retail's earlier-time branch is now + hi:~lo + 1 (= now + hi:0 + 2^32 - lo). */
            uint64_t delta = earlier
                ? now + ((previous & UINT64_C(0xffffffff00000000)) |
                         (uint32_t)~(uint32_t)previous) + 1u
                : now - previous;
            uint32_t elapsed = (uint32_t)(delta >> 10);

            lo = last[0];
            hi = last[1];
            if ((lo | hi) != 0 && elapsed <= 4999)
                return 0;

            mesh_roots_memcpy(payload, ie + 12, sizeof payload);
            wifi_mesh_event_post(58, payload, sizeof payload);
            now = roots_clock();
            last[0] = (uint32_t)now;
            last[1] = (uint32_t)(now >> 32);
            return 0;
        }

        if (esp_mesh_get_conflict_root_state(ie, &index, 4128, yield) != 3)
            return 0;
        event_index = index;
        esp_mesh_update_conflict_root(ie, event_index, 4131, yield);
        break;

    case 3:
        if (mesh_roots_memcmp(mac, ie + 4, 6) == 0)
            return 0;

        index = esp_mesh_find_conflict_root(ie + 4, 4146, gone);
        if (index == UINT32_MAX) {
            mesh_roots_memcpy(payload, ie, sizeof payload);
            wifi_mesh_event_post(59, payload, sizeof payload);
        } else {
            esp_mesh_remove_conflict_root(ie + 4, 4171, gone);
        }
        return 0;

    default:
        wifi_log(1, 0x200000, 2, unknown, 4176, (int32_t)type);
        return 0;
    }

    uint32_t record = s_mesh_conflict_roots + 24u * event_index;
    mesh_roots_memcpy(payload, (const void *)(uintptr_t)(record + 13u),
                      sizeof payload);
    wifi_mesh_event_post(57, payload, sizeof payload);
    return 0;
}
