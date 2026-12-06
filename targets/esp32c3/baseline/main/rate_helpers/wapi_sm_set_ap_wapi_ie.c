/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void *wapi_ie_copy(void *, const void *, size_t) __asm__("memcpy");

typedef void *ie_pointer_t __attribute__((__may_alias__));
typedef uint32_t ie_length_t __attribute__((__may_alias__));
typedef void (*osi_free_t)(void *);
typedef void *(*osi_alloc_t)(size_t);

int wapi_sm_set_ap_wapi_ie(uint8_t *sm, uint8_t *ie, uint32_t len)
{
    if (sm == NULL)
        return -1;

    ie_pointer_t *const ap_ie = (ie_pointer_t *)(sm + 296);
    ie_length_t *const ap_ie_len = (ie_length_t *)(sm + 300);

    ((osi_free_t)g_osi_funcs_p[176 / 4])(*ap_ie);

    if (ie == NULL || len == 0) {
        wifi_log(1, 4, 2, "WAPI: clearing AP RSN IE.");
        *ap_ie = NULL;
        *ap_ie_len = 0;
        return 0;
    }

    void *copy = ((osi_alloc_t)g_osi_funcs_p[360 / 4])(len);
    *ap_ie = copy;
    if (copy == NULL)
        return -1;

    wapi_ie_copy(copy, ie, len);
    *ap_ie_len = len;
    return 0;
}
