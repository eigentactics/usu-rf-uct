/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Use the external symbol without allowing builtin memcmp expansion. */
extern int wapi_external_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef const void *wapi_table_ptr __attribute__((__may_alias__));
typedef void (*wapi_addr_callback)(uint8_t *, uint8_t *, uintptr_t)
    __attribute__((__may_alias__));

int wapi_check_addid(uint8_t *, uint8_t *);

/* The original entry also consumes the incoming RV32 a2 register. */
int wapi_check_addid_entry(uint8_t *, uint8_t *, uintptr_t)
    __asm__("wapi_check_addid");

int wapi_check_addid_entry(uint8_t *state, uint8_t *addid, uintptr_t incoming_a2)
{
    const uint8_t *table = *(const wapi_table_ptr *)state;
    wapi_addr_callback get_addr = *(const wapi_addr_callback *)(table + 8);
    uint8_t local_addr[8] __attribute__((__aligned__(4)));

    /* The original indirect call leaves a2 unchanged. */
    get_addr(state, local_addr, incoming_a2);

    if (wapi_external_memcmp(addid, local_addr, 6) == 0 &&
        wapi_external_memcmp(addid + 6, state + 204, 6) == 0)
        return 0;

    wifi_log(1, 4, 1, "WAPI: %s: Invalid ADDID(%s).",
             (const char *)incoming_a2, (const char *)addid);
    return -1;
}
