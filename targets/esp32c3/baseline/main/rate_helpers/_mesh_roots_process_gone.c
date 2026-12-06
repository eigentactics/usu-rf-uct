/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];

extern void _mesh_remove_gone(uint32_t, uint32_t, uint32_t);
extern void *_wifi_vnd_ext_mesh_roots_malloc(uint32_t, uint32_t);
extern void roots_free(uint32_t)
    __asm__("_wifi_vnd_ext_mesh_roots_free.part.0");
extern uint32_t is_zero_addr(const void *);

/* Keep these as external calls even when compiling with builtins enabled. */
extern int roots_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *roots_memset(void *, int, size_t) __asm__("memset");
extern void *roots_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t roots_word __attribute__((__may_alias__));

uint32_t _mesh_roots_process_gone(uint32_t arg0, uint32_t gone, uint32_t arg2)
{
    uint8_t *const state = wifi_vnd_ext_mesh_roots;
    const uint8_t count = state[25];
    const uint8_t other_count = state[17];
    const uint32_t records = *(const roots_word *)(state + 28);
    const uint32_t other_records = *(const roots_word *)(state + 20);
    uint8_t removed = 0;

    for (unsigned i = 0; i < count; ++i) {
        void *addr = (void *)(uintptr_t)(records + 12u * i + 4u);

        if (gone != 0) {
            const void *gone_addr = (const void *)(uintptr_t)(gone + 4u);

            if (roots_memcmp(addr, gone_addr, 6) == 0) {
                roots_memset(addr, 0, 6);
                ++removed;
                _mesh_remove_gone(arg0, gone, arg2);
            }
        } else {
            for (unsigned j = 0; j < other_count; ++j) {
                const void *other_addr =
                    (const void *)(uintptr_t)(other_records + 12u * j + 4u);

                if (roots_memcmp(addr, other_addr, 6) == 0) {
                    ++removed;
                    roots_memset(addr, 0, 6);
                }
            }
        }
    }

    if (removed == 0)
        return 0;

    const uint8_t remaining = (uint8_t)(count - removed);
    const uint8_t size = (uint8_t)(12u * remaining);

    if (size == 0) {
        roots_free(3);
    } else {
        void *replacement = _wifi_vnd_ext_mesh_roots_malloc(3, size);

        if (replacement != NULL) {
            uint8_t copied = 0;

            for (unsigned i = 0; i < count; ++i) {
                const uint32_t record = records + 12u * i;

                if (is_zero_addr((const void *)(uintptr_t)(record + 4u)) == 0) {
                    void *dest = (void *)((uintptr_t)replacement + 12u * copied);

                    ++copied;
                    roots_memcpy(dest, (const void *)(uintptr_t)record, 12);
                }
            }

            roots_free(3);
            *(roots_word *)(state + 28) = (uint32_t)(uintptr_t)replacement;
            state[25] = remaining;
        }
    }

    state[24] = (uint8_t)((state[24] & 0xfeu) | (state[25] != 0));
    return 0;
}
