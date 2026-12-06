/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_mf_cache_list[];

extern uint32_t esp_openthread_get_alloc_caps(void);
extern void *heap_caps_calloc(size_t count, size_t size, uint32_t caps);

extern void update_mcast_filter_cache_list(void *arg);
extern void sys_untimeout(void (*handler)(void *), void *arg);
extern void sys_timeout(uint32_t milliseconds, void (*handler)(void *), void *arg);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load_word(const void *base, size_t offset)
{
    return *(const alias_u32 *)((const uint8_t *)base + offset);
}

static inline void store_word(void *base, size_t offset, uint32_t value)
{
    *(alias_u32 *)((uint8_t *)base + offset) = value;
}

uint32_t esp_openthread_mcast_filter(uint32_t arg0, uint32_t arg1,
                                    uint32_t arg2, uint32_t arg3)
{
    const uint8_t *src = (const uint8_t *)(uintptr_t)arg0;
    const uint8_t *dst = (const uint8_t *)(uintptr_t)arg1;
    const uint32_t s0 = load_word(src, 0);
    const uint32_t s1 = load_word(src, 4);
    const uint32_t s2 = load_word(src, 8);
    const uint32_t s3 = load_word(src, 12);
    const uint32_t d0 = load_word(dst, 0);
    const uint32_t d1 = load_word(dst, 4);
    const uint32_t d2 = load_word(dst, 8);
    const uint32_t d3 = load_word(dst, 12);

    void *entry = (void *)(uintptr_t)load_word(s_mf_cache_list, 0);
    for (; entry != NULL; entry = (void *)(uintptr_t)load_word(entry, 0)) {
        if (load_word(entry, 8) != s0 ||
            load_word(entry, 12) != s1 ||
            load_word(entry, 16) != s2 ||
            load_word(entry, 20) != s3 ||
            load_word(entry, 28) != d0 ||
            load_word(entry, 32) != d1 ||
            load_word(entry, 36) != d2 ||
            load_word(entry, 40) != d3) {
            continue;
        }

        if (load_word(entry, 48) != arg2 || load_word(entry, 52) != arg3) {
            return 0;
        }

        sys_untimeout(update_mcast_filter_cache_list, entry);
        sys_timeout(10000, update_mcast_filter_cache_list, entry);
        return 1;
    }

    const uint8_t dst_zone = dst[16];
    const uint8_t src_zone = src[16];
    const uint32_t caps = esp_openthread_get_alloc_caps();
    entry = heap_caps_calloc(1, 56, caps);
    if (entry == NULL) {
        return 0;
    }

    const uint32_t old_head = load_word(s_mf_cache_list, 0);
    store_word(entry, 8, s0);
    store_word(entry, 12, s1);
    store_word(entry, 16, s2);
    store_word(entry, 20, s3);
    ((uint8_t *)entry)[24] = src_zone;
    store_word(entry, 28, d0);
    store_word(entry, 32, d1);
    store_word(entry, 36, d2);
    store_word(entry, 40, d3);
    ((uint8_t *)entry)[44] = dst_zone;
    store_word(entry, 52, arg3);
    store_word(entry, 48, arg2);
    store_word(entry, 0, 0);
    store_word(entry, 4, 0);

    const uint32_t new_head = (uint32_t)(uintptr_t)entry;
    if (old_head != 0) {
        store_word(entry, 0, old_head);
        store_word((void *)(uintptr_t)old_head, 4, new_head);
    }
    store_word(s_mf_cache_list, 0, new_head);

    sys_timeout(10000, update_mcast_filter_cache_list, entry);
    return 1;
}
