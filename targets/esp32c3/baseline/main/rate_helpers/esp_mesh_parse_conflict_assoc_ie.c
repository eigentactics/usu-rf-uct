/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint8_t mesh_w51_monitor_time_start_5[8];
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_topology;
extern uint32_t s_mesh_conflict_roots;
extern void **g_osi_funcs_p;

extern void ieee80211_mesh_quick_get(const void *, unsigned, void *);
extern int is_zero_addr(const void *);
extern int ieee80211_is_mesh_roots_announce(void *, unsigned);
extern int ieee80211_is_mesh_roots_yield(const void *);
extern int ieee80211_is_mesh_roots_fixed(const void *);
extern int ieee80211_is_mesh_roots_gone(const void *);
extern int mesh_is_new_found_conflict_root(void *, int32_t *, unsigned,
                                           const char *);
extern void ieee80211_vnd_mesh_roots_set(unsigned, void *, unsigned);
extern void wifi_get_macaddr(unsigned, void *);
extern void esp_mesh_remove_conflict_root(const void *, unsigned, const char *);
extern int esp_mesh_get_conflict_root_state(void *, int32_t *, unsigned,
                                            const char *);
extern void esp_mesh_update_conflict_root(void *, int32_t, unsigned,
                                          const char *);
extern void wifi_mesh_event_post(unsigned, const void *, size_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Keep these as external calls even when building with libc builtins enabled. */
extern void *assoc_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *assoc_fill(void *, int, size_t) __asm__("memset");
extern int assoc_compare(const void *, const void *, size_t) __asm__("memcmp");
extern int assoc_format(char *, const char *, ...) __asm__("sprintf");

typedef uint64_t (*mesh_clock_fn)(void);
typedef uint32_t (*mesh_log_clock_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

struct conflict_assoc_root {
    uint16_t layer;
    uint16_t capacity;
    uint8_t addr[6];
    uint8_t rssi;
    uint8_t reserved;
};

_Static_assert(sizeof(struct conflict_assoc_root) == 12, "root record size");
_Static_assert(offsetof(struct conflict_assoc_root, addr) == 4, "address offset");
_Static_assert(offsetof(struct conflict_assoc_root, rssi) == 10, "RSSI offset");

static uint16_t assoc_load16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t assoc_load32(const void *src)
{
    const uint8_t *p = src;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void assoc_store32(void *dst, uint32_t value)
{
    uint8_t *p = dst;
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static uint64_t assoc_monitor_start(void)
{
    return (uint64_t)assoc_load32(mesh_w51_monitor_time_start_5) |
           ((uint64_t)assoc_load32(mesh_w51_monitor_time_start_5 + 4) << 32);
}

static uint64_t assoc_clock(void)
{
    return ((mesh_clock_fn)g_osi_funcs_p[264 / 4])();
}

static const void *assoc_local_ie(void)
{
    return (const void *)(uintptr_t)(assoc_load32(esp_mesh_appie) + UINT32_C(2));
}

#define ASSOC_MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

uint32_t esp_mesh_parse_conflict_assoc_ie(uint32_t sender_addr, void *arg)
{
    const uint8_t *ie = (const uint8_t *)(uintptr_t)assoc_load32(arg);
    const uint8_t *sender = (const uint8_t *)(uintptr_t)sender_addr;
    const uint64_t sign = UINT64_C(1) << 63;

    if (ie == NULL || sender_addr == 0)
        return UINT32_MAX;

    if (assoc_monitor_start() == 0) {
        uint64_t start = assoc_clock();
        assoc_store32(mesh_w51_monitor_time_start_5, (uint32_t)start);
        assoc_store32(mesh_w51_monitor_time_start_5 + 4, (uint32_t)(start >> 32));
    }

    uint64_t sample = assoc_clock();
    uint64_t start = assoc_monitor_start();
    int earlier = (sample ^ sign) < (start ^ sign);

    sample = assoc_clock();
    start = assoc_monitor_start();
    uint64_t elapsed;
    if (earlier)
        /* Retail complements only the low word: sample + hi:~lo + 1. */
        elapsed = sample + ((start & UINT64_C(0xffffffff00000000)) |
                            (uint32_t)~(uint32_t)start) + 1u;
    else
        elapsed = sample - start;

    if ((elapsed & sign) != 0 || (elapsed >> 10) < UINT64_C(10000))
        return UINT32_MAX;

    _Alignas(4) uint8_t local_addr[6] = {0};
    ieee80211_mesh_quick_get(assoc_local_ie(), 15, local_addr);
    if (is_zero_addr(local_addr))
        return UINT32_MAX;

    uint8_t role = ie[7];
    if (role == 0)
        return UINT32_MAX;

    const uint8_t *root_addr = ie + 31;
    if (is_zero_addr(root_addr))
        return UINT32_MAX;
    if (assoc_compare(root_addr, local_addr, 6) == 0)
        return UINT32_MAX;

    int rssi = (int)(int8_t)ie[37];
    if (rssi == -120)
        return UINT32_MAX;

    if (role == 1 && assoc_compare(sender, root_addr, 6) != 0) {
        int layer;
        int layer_base;
        if (g_mesh_topology == 0) {
            layer_base = ie[15];
            layer = ie[14] + layer_base;
        } else {
            layer_base = assoc_load16(ie + 60);
            layer = assoc_load16(ie + 58) + layer_base;
        }

        wifi_log(1, 0x200000, 2,
                 "%d<unexpected>bssid:%02x:%02x:%02x:%02x:%02x:%02x, "
                 "rc_addr:%02x:%02x:%02x:%02x:%02x:%02x, "
                 "layer:%d(cap:%d), assoc:%d(cap:%d), cap(root:%d, self:%d), "
                 "rc_rssi:%d",
                 5014, ASSOC_MAC_ARGS(sender), ASSOC_MAC_ARGS(root_addr),
                 layer_base, layer, (int)ie[17], (int)ie[16],
                 (int)assoc_load16(ie + 20), (int)assoc_load16(ie + 22), rssi);

        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_write_fn write_log = (mesh_log_write_fn)osi[332 / 4];
            if (write_log != NULL) {
                uint32_t stamp = ((mesh_log_clock_fn)osi[340 / 4])();
                static const char tag[] = "mesh";
                write_log(1, tag, "E (%d) %s: [%s,%d] pandora\n\n",
                          (int32_t)stamp, tag, "mesh_quick.c", 5026);
            }
        }
    }

    _Alignas(4) struct conflict_assoc_root root;
    root.layer = (uint16_t)(g_mesh_max_layer - 1);
    root.capacity = assoc_load16(ie + 20);
    root.rssi = ie[37];
    root.reserved = 0;
    assoc_copy(root.addr, root_addr, 6);

    if (ie[7] != 1) {
        if (ieee80211_is_mesh_roots_announce(&root, 0) ||
            ieee80211_is_mesh_roots_yield(root_addr) ||
            ieee80211_is_mesh_roots_fixed(root_addr) ||
            ieee80211_is_mesh_roots_gone(root_addr))
            return 0;
    }

    int32_t index = -1;
    _Alignas(4) char description[36];
    assoc_store32(description, 0);
    assoc_fill(description + 4, 0, 32);
    assoc_format(description, "recv assoc from %02x:%02x:%02x:%02x:%02x:%02x",
                 ASSOC_MAC_ARGS(sender));

    int found = mesh_is_new_found_conflict_root(&root, &index, 5080, description);
    root.layer = (uint16_t)(g_mesh_max_layer - 1);
    ieee80211_vnd_mesh_roots_set(0, &root, 1);

    uint8_t local_role = UINT8_C(0xa5);
    ieee80211_mesh_quick_get(assoc_local_ie(), 0, &local_role);

    _Alignas(4) uint8_t event_data[12];
    if (local_role != 1) {
        assoc_store32(event_data, 0);
        event_data[4] = 0;
        event_data[5] = 0;
        wifi_get_macaddr(1, event_data);
        if (assoc_compare(root.addr, event_data, 6) == 0)
            esp_mesh_remove_conflict_root(event_data, 5100, "non-root, recv assoc");
    } else {
        if (found != 0 ||
            esp_mesh_get_conflict_root_state(&root, &index, 5107, "recv assoc") == 3) {
            if (found == 0)
                esp_mesh_update_conflict_root(&root, index, 5111, description);

            uint32_t entry = s_mesh_conflict_roots + (uint32_t)index * UINT32_C(24);
            root.rssi = *(const uint8_t *)(uintptr_t)(entry + UINT32_C(23));
            assoc_copy(event_data, &root, 12);
            wifi_mesh_event_post(56, event_data, 12);
            return 0;
        }
    }

    esp_mesh_update_conflict_root(&root, index, 5132, description);
    return 0;
}
