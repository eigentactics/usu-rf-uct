/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

extern int mesh_compare(const void *, const void *, size_t) __asm__("memcmp");

static uint32_t mesh_load_word(const void *address)
{
    return *(const volatile mesh_word_t *)address;
}

static void mesh_store_word(void *address, uint32_t value)
{
    *(volatile mesh_word_t *)address = value;
}

uint32_t esp_mesh_ap_list_find_invalid(uint32_t mode, void *list,
                                       uint32_t key_address, uint32_t now)
{
    if (key_address == 0 || list == NULL)
        return 0;

    const unsigned char *key = (const unsigned char *)(uintptr_t)key_address;
    uint32_t entry_address = mesh_load_word(list);

    while (entry_address != 0) {
        unsigned char *entry = (unsigned char *)(uintptr_t)entry_address;

        if (mesh_compare(entry, key, 6) != 0) {
            entry_address = mesh_load_word(entry + 112);
            continue;
        }

        uint32_t info_address = mesh_load_word(key + 92);
        volatile unsigned char *flag = entry + 108;

        switch (mode) {
        case 2:
            if (*flag == 0)
                return 1;
            *flag = 0;
            mesh_store_word(entry + 104, now);
            return 0;

        case 3: {
            if (*flag != 0)
                return 0;
            uint32_t elapsed = now - mesh_load_word(entry + 104);
            if (elapsed <= 9 || elapsed > UINT32_C(0x7fffffff))
                return 1;
            *flag = 1;
            return 0;
        }

        case 1:
            if (*flag != 0 || info_address == 0)
                return 0;
            if (*(const unsigned char *)(uintptr_t)info_address + 0) {
                /* The decision uses byte 7 of the pointed-to record. */
            }
            if (((const unsigned char *)(uintptr_t)info_address)[7] != 0) {
                mesh_store_word(entry + 104, now);
                return 1;
            }
            *flag = 1;
            return 0;

        default:
            return 1;
        }
    }

    return 0;
}
