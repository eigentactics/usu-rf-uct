/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Keep the external memset call even when the compiler could inline it. */
extern void *wapi_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t wapi_u16 __attribute__((__may_alias__));
typedef uint32_t wapi_u32 __attribute__((__may_alias__));
typedef void (*wapi_release_fn)(void *);

int wapi_validate_pdu(uint8_t *state, uint8_t *pdu, uint32_t len)
{
    int result = 0;

    if ((unsigned)state[426] + 1u != pdu[10]) {
        wifi_log(1, 4, 1, "WAPI: wapi_validate_pud() wrong fragment number\n");
        result = -1;
    }

    unsigned packet_number = (unsigned)pdu[8] | ((unsigned)pdu[9] << 8);
    if (*(const wapi_u16 *)(state + 424) != packet_number) {
        wifi_log(1, 4, 1, "WAPI: wapi_validate_pud() wrong packet number\n");
        result = -1;
    }

    if (state[419] != pdu[3]) {
        wifi_log(1, 4, 1, "WAPI: wapi_validate_pud() wrong packet type\n");
        result = -1;
    }

    /* RV32 addition wraps before the signed size comparison. */
    uint32_t total = len + *(const wapi_u32 *)(state + 412);
    if ((int32_t)total > 0x4000) {
        wifi_log(1, 4, 1, "WAPI: fragmentation MAX_PACKET_SIZE\n");
        result = -1;
    }

    if (*(const wapi_u32 *)(state + 408) == 0) {
        wifi_log(1, 4, 1, "WAPI: frame_buf is NULL\n");
        result = -1;
    }

    if (result != 0) {
        void **osi = g_osi_funcs_p;
        void *frame = (void *)(uintptr_t)*(const wapi_u32 *)(state + 408);

        *(wapi_u16 *)(state + 368) = 0;
        ((wapi_release_fn)osi[44])(frame);
        *(wapi_u32 *)(state + 408) = 0;
        *(wapi_u32 *)(state + 412) = 0;
        wapi_memset(state + 416, 0, 12);
    }

    return result;
}
