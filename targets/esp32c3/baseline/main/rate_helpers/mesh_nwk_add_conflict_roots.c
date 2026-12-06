/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern uint16_t g_mesh_max_layer;
extern void **g_osi_funcs_p;

extern uint32_t mesh_is_yield_root(void *, void *);
extern void esp_wifi_vnd_roots_set(void *);

/* Keep these as external calls even when their sizes are constant. */
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

struct roots_request {
    uint16_t flags;
    uint8_t *records;
    uint8_t storage[24];
};

_Static_assert(offsetof(struct roots_request, records) == 4, "RV32 layout");
_Static_assert(offsetof(struct roots_request, storage) == 8, "RV32 layout");

static uint32_t null_argument(unsigned line)
{
    if (g_log_level > 2u) {
        void **ops = g_osi_funcs_p;
        if (ops != NULL) {
            log_write_fn write_log = (log_write_fn)ops[83];
            if (write_log != NULL) {
                static const char tag[] = "mesh";
                static const char format[] = "I (%d) %s: %s %u null args\n";
                log_timestamp_fn timestamp = (log_timestamp_fn)ops[85];
                uint32_t now = timestamp();
                write_log(3u, tag, format, now, tag, "mesh_parent.c", line);
            }
        }
    }
    return UINT32_C(0x4008);
}

uint32_t mesh_nwk_add_conflict_roots(void *first, void *second,
                                     void *table, void *unused)
{
    uint8_t *a = first;
    uint8_t *b = second;
    uint8_t *entries = table;
    struct roots_request request;
    uint32_t yield;
    unsigned i;

    (void)unused;
    if (a == NULL)
        return null_argument(2600u);
    if (b == NULL)
        return null_argument(2601u);
    if (entries == NULL)
        return null_argument(2602u);

    call_memset(request.storage, 0, sizeof request.storage);
    yield = mesh_is_yield_root(first, second);
    if (yield != 0) {
        unsigned old_flags;
        uint16_t layer;

        /* The original retains bit 0 of an uninitialized stack halfword. */
        __asm__ volatile ("lhu %0, 0(%1)"
                          : "=r"(old_flags)
                          : "r"(&request.flags)
                          : "memory");
        request.flags = (uint16_t)((old_flags & 1u) | 0x0202u);

        layer = (uint16_t)(g_mesh_max_layer - 1u);
        b[0] = (uint8_t)layer;
        b[1] = (uint8_t)(layer >> 8);
        call_memcpy(request.storage, b, 12);

        a[0] = (uint8_t)layer;
        a[1] = (uint8_t)(layer >> 8);
        call_memcpy(request.storage + 12, a, 12);

        request.records = request.storage;
        esp_wifi_vnd_roots_set(&request);
    }

    for (i = 0; i < 10u; ++i) {
        uint8_t *slot = entries + 7u * i;
        if ((slot[1] & 4u) != 0 &&
            call_memcmp(slot + 2, b + 4, 6) == 0)
            goto update_yield;
    }

    for (i = 0; i < 10u; ++i) {
        uint8_t *slot = entries + 7u * i;
        if ((slot[1] & 4u) == 0) {
            call_memcpy(slot + 2, b + 4, 6);
            slot[1] = (uint8_t)((slot[1] & 0xf8u) | 4u);
            entries[0] = (uint8_t)(entries[0] + 1u);
            break;
        }
    }

update_yield:
    /* If all ten slots are occupied and none matches, i remains 10. */
    entries[7u * i + 1u] =
        (uint8_t)((entries[7u * i + 1u] & 0xfdu) | ((yield & 1u) << 1));
    return 0;
}
