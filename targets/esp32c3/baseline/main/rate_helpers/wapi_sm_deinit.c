/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *gWapiSm;
extern void **g_osi_funcs_p;
extern int ieee80211_unregister_wapi_cb(void);

typedef void (*wapi_free_fn)(void *);

static void *wapi_load_ptr(const unsigned char *p)
{
    uint32_t word = (uint32_t)p[0]
                  | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16)
                  | ((uint32_t)p[3] << 24);
    return (void *)(uintptr_t)word;
}

static void wapi_free(void *ptr)
{
    /* The free callback is at byte offset 176 in the RV32 OSI table. */
    wapi_free_fn fn = (wapi_free_fn)g_osi_funcs_p[176 / sizeof(void *)];
    fn(ptr);
}

int wapi_sm_deinit(void)
{
    unsigned char *sm = gWapiSm;

    if (sm == 0)
        return -1;

    wapi_free(wapi_load_ptr(sm + 288));
    wapi_free(wapi_load_ptr(sm + 296));
    wapi_free(wapi_load_ptr(sm));
    wapi_free(wapi_load_ptr(sm + 408));
    wapi_free(sm);
    gWapiSm = 0;

    return ieee80211_unregister_wapi_cb();
}
