/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint8_t s_mesh_roots_ie_life[32];
extern uint32_t s_mesh_conflict_roots;

extern const char *roots_type2str(unsigned);
extern int esp_mesh_get_router_bssid(uint8_t *);

/* Preserve the incoming argument registers at the first call. */
extern uint32_t get_vnd_roots_len(void *, void *, void *, void *)
    __asm__("mesh_get_vnd_roots_len");

/* The original returns the RV32 a0 value left by its final wifi_log call. */
extern uint32_t wifi_log_result(unsigned, unsigned, unsigned, const char *, ...)
    __asm__("wifi_log");

static unsigned load_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static const uint8_t *conflict_roots(void)
{
    return (const uint8_t *)(uintptr_t)s_mesh_conflict_roots;
}

uint32_t print_roots_ie(void *arg0, void *arg1, void *arg2, void *arg3)
{
    uint32_t len = get_vnd_roots_len(arg0, arg1, arg2, arg3);
    const uint8_t *ie = wifi_vnd_ext_mesh_roots;

    wifi_log_result(1, 0x200000, 2,
        "<debug>my_ie_len:%d, [used:%d,%d,%d,%d] "
        "<announce:%d, yield:%d, fixed:%d, gone:%d>, expire<fixed:%d, gone:%d>",
        (int)len, ie[0] & 1, ie[8] & 1, ie[16] & 1, ie[24] & 1,
        ie[1], ie[9], ie[17], ie[25],
        s_mesh_roots_ie_life[0], s_mesh_roots_ie_life[16]);

    for (int i = 0; i < 4; ++i, ie += 8) {
        unsigned flags = ie[0];
        if (!(flags & 1u))
            continue;

        const char *type = roots_type2str(flags >> 1);
        wifi_log_result(1, 0x200000, 2, "<debug>%s, count:%d, used:%d",
                        type, ie[1], 1);

        const uint8_t *entry = (const uint8_t *)(uintptr_t)load_le32(ie + 4);
        for (int j = 0; j < ie[1]; ++j, entry += 12) {
            wifi_log_result(1, 0x200000, 2,
                "        [%d]ttl:%d, %02x:%02x:%02x:%02x:%02x:%02x, rssi:%d, cap:%d",
                j, (int)load_le16(entry),
                (unsigned)entry[4], (unsigned)entry[5], (unsigned)entry[6],
                (unsigned)entry[7], (unsigned)entry[8], (unsigned)entry[9],
                (int)(int8_t)entry[10], (int)load_le16(entry + 2));
        }
    }

    uint8_t bssid[6] = {0};
    esp_mesh_get_router_bssid(bssid);

    const uint8_t *roots = conflict_roots();
    uint32_t result = wifi_log_result(1, 0x200000, 2,
        "%d<debug>s_mesh_conflict_roots->num:%d, router BSSID:%02x:%02x:%02x:%02x:%02x:%02x",
        2446, roots ? roots[0] : 0,
        (unsigned)bssid[0], (unsigned)bssid[1], (unsigned)bssid[2],
        (unsigned)bssid[3], (unsigned)bssid[4], (unsigned)bssid[5]);

    roots = conflict_roots();
    if (roots && roots[0]) {
        for (int i = 0; i < 10; ++i) {
            const uint8_t *entry = conflict_roots() + 24 * i;
            if (!(entry[9] & 1))
                continue;

            uint64_t packed_time = (uint64_t)load_le32(entry + 1) |
                                   ((uint64_t)load_le32(entry + 5) << 32);
            long long last_found = (long long)((int64_t)packed_time >> 10);
            int expire = (int)(load_le32(entry + 9) >> 1);

            result = wifi_log_result(1, 0x200000, 2,
                "[%d]%02x:%02x:%02x:%02x:%02x:%02x[cap:%d, rssi:%d, ttl:%d]"
                "last_found_time:%lld, expire_time:%d",
                i, (unsigned)entry[17], (unsigned)entry[18], (unsigned)entry[19],
                (unsigned)entry[20], (unsigned)entry[21], (unsigned)entry[22],
                (int)load_le16(entry + 15), (int)(int8_t)entry[23],
                (int)load_le16(entry + 13), last_found, expire);
        }
    }

    return result;
}
