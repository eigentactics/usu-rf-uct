/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wapi_put_be32(uint8_t **, uint32_t);
extern void *wapi_copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t wapi_alias_u32 __attribute__((__may_alias__));
typedef void *wapi_alias_ptr __attribute__((__may_alias__));
typedef void *(*wapi_alloc_fn)(size_t);

int wapi_sm_set_assoc_wapi_ie_default(uint8_t *sm, uint8_t *ie,
                                     uint32_t *ie_len)
{
    if (sm == NULL)
        return -1;

    uint32_t capacity = *ie_len;
    if (capacity < 24)
        return -1;

    uint32_t pairwise = *(const wapi_alias_u32 *)(sm + 372);
    uint32_t group = *(const wapi_alias_u32 *)(sm + 376);
    uint32_t akm = *(const wapi_alias_u32 *)(sm + 380);

    ie[0] = 68;
    ie[2] = 1;
    ie[4] = 1;
    uint8_t *pos = ie + 6;
    ie[1] = 0;
    ie[3] = 0;
    ie[5] = 0;

    uint32_t akm_suite;
    if (akm == 0x2000) {
        akm_suite = 0x00147201;
    } else if (akm == 0x1000) {
        akm_suite = 0x00147202;
    } else {
        wifi_log(1, 4, 1, "Invalid AKM mode (%d).", (int32_t)akm);
        return -1;
    }

    wapi_put_be32(&pos, akm_suite);
    pos[0] = 1;
    pos[1] = 0;
    pos += 2;

    if (pairwise != 0x400) {
        wifi_log(1, 4, 1, "Invalid pairwise cipher (%d).", (int32_t)pairwise);
        return -1;
    }
    wapi_put_be32(&pos, 0x00147201);

    if (group != pairwise) {
        wifi_log(1, 4, 1, "Invalid group cipher (%d).", (int32_t)group);
        return -1;
    }
    wapi_put_be32(&pos, 0x00147201);

    pos[0] = 0;
    pos[1] = 0;
    pos[2] = 0;
    pos[3] = 0;
    uint32_t written = (uint32_t)((uintptr_t)(pos + 4) - (uintptr_t)ie);
    ie[1] = (uint8_t)(written - 2);

    if (written > capacity) {
        wifi_log(1, 0x800, 1, "%s %d\n", "wapi_glue.c", 237);
        for (;;) {
        }
    }
    if (written > INT32_MAX)
        return -1;
    if (written != 24) {
        wifi_log(1, 0x800, 1, "%s %d\n", "wapi_glue.c", 377);
        for (;;) {
        }
    }

    *ie_len = written;
    wapi_alias_ptr *saved_ie = (wapi_alias_ptr *)(sm + 288);
    if (*saved_ie != NULL)
        return 0;

    wapi_alloc_fn alloc = (wapi_alloc_fn)g_osi_funcs_p[90];
    void *copy = alloc(24);
    *saved_ie = copy;
    if (copy == NULL)
        return -1;

    wapi_copy_bytes(copy, ie, *ie_len);
    *(wapi_alias_u32 *)(sm + 292) = *ie_len;
    return 0;
}
