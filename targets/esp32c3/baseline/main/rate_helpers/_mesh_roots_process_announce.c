/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint8_t esp_mesh_appie[64];

extern void ieee80211_mesh_quick_get(const void *, uint32_t, void *);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern uint32_t is_zero_addr(const uint8_t *);
extern uint8_t *_wifi_vnd_ext_mesh_roots_malloc(uint32_t, uint32_t);
extern void roots_free(uint32_t)
    __asm__("_wifi_vnd_ext_mesh_roots_free.part.0");

extern int roots_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *roots_memset(void *, int, size_t) __asm__("memset");
extern void *roots_memcpy(void *, const void *, size_t) __asm__("memcpy");

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static inline void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static inline uint8_t *address(uint32_t value)
{
    return (uint8_t *)(uintptr_t)value;
}

uint32_t _mesh_roots_process_announce(uint32_t mode)
{
    uint8_t *const roots = wifi_vnd_ext_mesh_roots;
    const uint32_t list2 = load_le32(roots + 20);
    const uint8_t count = roots[1];
    const uint32_t announce = load_le32(roots + 4);
    const uint32_t list1 = load_le32(roots + 12);
    const uint32_t list3 = load_le32(roots + 28);
    uint8_t ie_addr[6] = {0};
    uint8_t local_addr[6] = {0};
    uint8_t ie_type = 0xa5;
    uint32_t check1 = 0;
    uint8_t count2 = 0;
    uint8_t count3 = 0;
    uint8_t removed = 0;
    int changed = 0;

    if (count == 0)
        return 0;

    switch (mode) {
    case 1:
        check1 = load_le32(roots + 8) & 1u;
        break;
    case 2:
        count2 = roots[17];
        break;
    case 3:
        count3 = roots[25];
        break;
    case 4:
        check1 = load_le32(roots + 8) & 1u;
        count2 = roots[17];
        count3 = roots[25];
        break;
    }

    ieee80211_mesh_quick_get(address(load_le32(esp_mesh_appie) + 2u),
                            15, ie_addr);
    wifi_get_macaddr(1, local_addr);
    ieee80211_mesh_quick_get(address(load_le32(esp_mesh_appie) + 2u),
                            0, &ie_type);

    for (unsigned i = 0; i < count; ++i) {
        uint8_t *const mac = address(announce + 12u * i + 4u);

        if (ie_type != 1 && roots_memcmp(mac, local_addr, 6) == 0)
            goto remove_entry;
        if (roots_memcmp(mac, ie_addr, 6) == 0)
            goto remove_entry;
        if (check1 && roots_memcmp(mac, address(list1 + 4u), 6) == 0)
            goto remove_entry;

        for (unsigned j = 0; j < count2; ++j) {
            if (roots_memcmp(mac, address(list2 + 12u * j + 4u), 6) == 0) {
                changed = 1;
                break;
            }
        }

        for (unsigned j = 0; j < count3; ++j) {
            if (roots_memcmp(mac, address(list3 + 12u * j + 4u), 6) == 0)
                goto remove_entry;
        }

        /* This flag remains set across entries. */
        if (!changed)
            continue;

    remove_entry:
        ++removed;
        roots_memset(mac, 0, 6);
        changed = 1;
    }

    if (!changed)
        return 0;

    const uint8_t remaining = (uint8_t)(count - removed);
    const uint8_t length = (uint8_t)(12u * remaining);

    if (length == 0) {
        roots_free(0);
    } else {
        uint8_t *const replacement = _wifi_vnd_ext_mesh_roots_malloc(0, length);

        if (replacement != NULL) {
            uint8_t copied = 0;

            for (unsigned i = 0; i < count; ++i) {
                const uint32_t entry = announce + 12u * i;

                if (is_zero_addr(address(entry + 4u)) == 0) {
                    roots_memcpy(replacement + 12u * copied,
                                 address(entry), 12);
                    ++copied;
                }
            }

            roots_free(0);
            store_le32(roots + 4, (uint32_t)(uintptr_t)replacement);
            roots[1] = remaining;
        }
    }

    const uint8_t flags = roots[0];
    roots[0] = (uint8_t)((flags & 0xfeu) | (roots[1] != 0));
    return 0;
}
