/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint8_t esp_mesh_appie[64];

extern void ieee80211_mesh_quick_get(const uint8_t *, unsigned, void *);
extern uint32_t _mesh_check_roots_gone(uint8_t *, uint32_t, unsigned);
extern void wifi_get_macaddr(unsigned, uint8_t *);
extern uint32_t mesh_is_new_found_conflict_root(uint8_t *, int32_t *,
                                                unsigned, const char *);
extern void esp_mesh_update_conflict_root(uint8_t *, int32_t,
                                          unsigned, const char *);
extern void esp_mesh_remove_conflict_root(uint8_t *, unsigned, const char *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Use the external comparison routine even for fixed-size MAC addresses. */
extern int mesh_mac_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef uint32_t mesh_alias_word __attribute__((__may_alias__));

static uint8_t *mesh_load_pointer(const uint8_t *slot)
{
    return (uint8_t *)(uintptr_t)*(const mesh_alias_word *)slot;
}

static const char timer_yield[] = "timer yield";
static const char remove_self[] = "<timer-yield>non-root, remove self";
static const char yielder_gone[] =
    "%d<timer-yield>yielder %02x:%02x:%02x:%02x:%02x:%02x is gone";
static const char forcer_gone[] =
    "%d<timer-yield>forcer %02x:%02x:%02x:%02x:%02x:%02x is gone";

struct timer_yield_scratch {
    uint8_t role;
    uint8_t field12;
    uint16_t field8;
    int32_t conflict_index;
    _Alignas(4) uint8_t appie_mac[6];
    _Alignas(4) uint8_t local_mac[6];
};

static void log_root_gone(const uint8_t *addr, unsigned line,
                          const char *format)
{
    wifi_log(1, 0x200000, 2, format, line,
             (unsigned)addr[0], (unsigned)addr[1], (unsigned)addr[2],
             (unsigned)addr[3], (unsigned)addr[4], (unsigned)addr[5]);
}

uint32_t _mesh_timer_process_yield(uint32_t arg)
{
    struct timer_yield_scratch scratch;
    const uint8_t *appie;
    uint8_t *record;
    unsigned count;

    if (arg == 0)
        return 258;
    if ((wifi_vnd_ext_mesh_roots[8] & 1u) == 0)
        return 0;

    appie = mesh_load_pointer(esp_mesh_appie) + 2;
    record = mesh_load_pointer(wifi_vnd_ext_mesh_roots + 12);
    count = wifi_vnd_ext_mesh_roots[9];

    scratch.role = 0xa5;
    ieee80211_mesh_quick_get(appie, 0, &scratch.role);
    for (unsigned i = 0; i < 6; ++i)
        scratch.appie_mac[i] = 0;
    ieee80211_mesh_quick_get(appie, 15, scratch.appie_mac);

    if (mesh_mac_memcmp(scratch.appie_mac, record + 4, 6) != 0 &&
        _mesh_check_roots_gone(record, arg, 1) == 1) {
        log_root_gone(record + 4, 0x8f6, yielder_gone);
        return 0;
    }

    if (mesh_mac_memcmp(scratch.appie_mac, record + 16, 6) != 0 &&
        _mesh_check_roots_gone(record + 12, arg, 1) == 1) {
        log_root_gone(record + 16, 0x900, forcer_gone);
        return 0;
    }

    scratch.conflict_index = -1;
    scratch.field12 = 0;
    scratch.field8 = 0;
    for (unsigned i = 0; i < 6; ++i)
        scratch.local_mac[i] = 0;
    wifi_get_macaddr(1, scratch.local_mac);

    for (unsigned i = 0; i < count; ++i, record += 12) {
        if (mesh_mac_memcmp(scratch.local_mac, record + 4, 6) != 0)
            continue;

        if (scratch.role != 1) {
            esp_mesh_remove_conflict_root(scratch.local_mac, 0x923,
                                          remove_self);
            continue;
        }

        if (mesh_is_new_found_conflict_root(record, &scratch.conflict_index,
                                            0x917, timer_yield) != 0)
            continue;

        appie = mesh_load_pointer(esp_mesh_appie) + 2;
        ieee80211_mesh_quick_get(appie, 12, &scratch.field12);
        ieee80211_mesh_quick_get(appie, 8, &scratch.field8);
        record[10] = scratch.field12;
        record[2] = (uint8_t)scratch.field8;
        record[3] = (uint8_t)(scratch.field8 >> 8);
        esp_mesh_update_conflict_root(record, scratch.conflict_index,
                                      0x91f, timer_yield);
    }

    return 0;
}
