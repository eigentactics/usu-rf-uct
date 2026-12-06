/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint16_t g_mesh_max_layer;
extern void **g_osi_funcs_p;

extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern uint32_t mesh_is_new_root_found(uint32_t, uint8_t *, uint8_t *);
extern void mesh_process_roots_ie_ttl(uint32_t, uint8_t *, uint8_t *, uint8_t);
extern void mesh_root_process_roots_ie(uint32_t, uint8_t *, uint8_t *);
extern void ieee80211_vnd_mesh_roots_set(uint32_t, uint8_t *, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Keep these as external calls even when their lengths are constant. */
extern int roots_compare(const void *, const void *, size_t) __asm__("memcmp");
extern void *roots_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t roots_word __attribute__((__may_alias__));
typedef uint32_t (*roots_timestamp_fn)(void);
typedef void (*roots_log_fn)(int, const char *, const char *, ...);

static uint32_t roots_load_word(const uint8_t *p)
{
    return *(const volatile roots_word *)p;
}

static uint16_t roots_load_ttl(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint16_t roots_decrement_ttl(uint8_t *p)
{
    uint16_t ttl = (uint16_t)(roots_load_ttl(p) - 1u);
    p[0] = (uint8_t)ttl;
    p[1] = (uint8_t)(ttl >> 8);
    return ttl;
}

static void roots_log_bad_count(uint32_t count, const uint8_t *sender)
{
    static const char label[] = "yield";
    static const char tag[] = "mesh";
    static const char file[] = "mesh_quick.c";
    static const char format[] = "E (%d) %s: [%s,%d] pandora\n\n";

    wifi_log(1, 0x200000, 2,
             "%d<error>%s count:%d != 2 from %02x:%02x:%02x:%02x:%02x:%02x", 0x10ea, label, (int32_t)count,
             (unsigned)sender[0], (unsigned)sender[1], (unsigned)sender[2],
             (unsigned)sender[3], (unsigned)sender[4], (unsigned)sender[5]);

    void **osi = g_osi_funcs_p;
    if (osi != NULL) {
        roots_log_fn log_write = (roots_log_fn)osi[83];
        if (log_write != NULL) {
            roots_timestamp_fn timestamp = (roots_timestamp_fn)osi[85];
            uint32_t now = timestamp();
            log_write(1, tag, format, (int32_t)now, tag, file, 0x10ec);
        }
    }
}

uint32_t mesh_process_roots_ie(uint32_t type, uint32_t count,
                               uint32_t records_addr, uint32_t sender_addr)
{
    if (type > 3 || count == 0 || records_addr == 0 || sender_addr == 0)
        return UINT32_MAX;

    uint8_t *record = (uint8_t *)(uintptr_t)records_addr;
    uint8_t *sender = (uint8_t *)(uintptr_t)sender_addr;
    _Alignas(4) uint8_t own_mac[6] = {0};

    wifi_get_macaddr(1, own_mac);

    const volatile uint8_t *slot = wifi_vnd_ext_mesh_roots + 8u * type;
    unsigned stored_count = slot[1];
    uint8_t *stored = (uint8_t *)(uintptr_t)
        roots_load_word(wifi_vnd_ext_mesh_roots + 8u * type + 4u);

    if (type == 1) {
        if (count != 2) {
            roots_log_bad_count(count, sender);
            return 0;
        }

        if (mesh_is_new_root_found(1, record, sender) != 0) {
            if (roots_compare(own_mac, record + 4, 6) != 0) {
                uint16_t first = roots_decrement_ttl(record);
                uint16_t second = roots_decrement_ttl(record + 12);
                if (first != 0) {
                    uint16_t limit = g_mesh_max_layer;
                    if (first < limit && second != 0 && second < limit)
                        ieee80211_vnd_mesh_roots_set(1, record, 2);
                }
            }
            mesh_root_process_roots_ie(1, record, sender);
        } else if ((roots_load_word(wifi_vnd_ext_mesh_roots + 8) & 1u) != 0) {
            uint16_t first = roots_decrement_ttl(record);
            uint16_t second = roots_decrement_ttl(record + 12);
            if (first != 0 && second != 0 &&
                roots_compare(record + 4, stored + 4, 6) == 0 &&
                roots_compare(record + 16, stored + 16, 6) == 0 &&
                first >= roots_load_ttl(stored)) {
                roots_copy(stored, record, 12);
                roots_copy(stored + 12, record + 12, 12);
            }
        }
        return 0;
    }

    int32_t n = (int32_t)count;
    if (type == 2) {
        for (int32_t i = 0; i < n; ++i, record += 12) {
            mesh_process_roots_ie_ttl(2, record, sender, (uint8_t)i);
            uint16_t ttl = roots_load_ttl(record);
            if (ttl != 0 && ttl < g_mesh_max_layer)
                ieee80211_vnd_mesh_roots_set(2, record, 1);
        }
        return 0;
    }

    for (int32_t i = 0; i < n; ++i, record += 12) {
        if (mesh_is_new_root_found(type, record, sender) != 0) {
            mesh_process_roots_ie_ttl(type, record, sender, (uint8_t)i);
            uint16_t ttl = roots_load_ttl(record);
            if (ttl != 0 && ttl < g_mesh_max_layer)
                ieee80211_vnd_mesh_roots_set(type == 0 ? 0 : 3, record, 1);
            mesh_root_process_roots_ie(type, record, sender);
        } else {
            uint8_t *entry = stored;
            for (unsigned j = 0; j < stored_count; ++j, entry += 12) {
                if (roots_compare(record + 4, entry + 4, 6) == 0 &&
                    roots_load_ttl(record) >= roots_load_ttl(entry))
                    roots_copy(entry, record, 12);
            }
        }
    }

    return 0;
}
