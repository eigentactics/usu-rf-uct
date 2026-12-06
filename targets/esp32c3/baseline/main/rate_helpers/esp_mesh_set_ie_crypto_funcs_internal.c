/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_ie_crypto_funcs_set_progress(void *);
extern int ieee80211_ioctl(void *);

struct mesh_ie_crypto_request {
    uint8_t command;
    uint8_t reserved_1[3];
    int (*handler)(void *);
    uint16_t field_8;
    uint8_t field_10;
    uint8_t reserved_11;
    const void *crypto_funcs;
    uint8_t reserved_16[8];
};

_Static_assert(offsetof(struct mesh_ie_crypto_request, handler) == 4, "handler offset");
_Static_assert(offsetof(struct mesh_ie_crypto_request, field_8) == 8, "field_8 offset");
_Static_assert(offsetof(struct mesh_ie_crypto_request, field_10) == 10, "field_10 offset");
_Static_assert(offsetof(struct mesh_ie_crypto_request, crypto_funcs) == 12, "crypto_funcs offset");
_Static_assert(sizeof(struct mesh_ie_crypto_request) == 24, "request size");

int esp_mesh_set_ie_crypto_funcs_internal(const void *crypto_funcs)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    typedef void *(*zalloc_fn)(size_t);
    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / 4];
    struct mesh_ie_crypto_request *request = zalloc(sizeof(*request));
    if (request == NULL)
        return 0x101;

    request->command = 57;
    request->field_8 = 0;
    request->field_10 = 0;
    request->crypto_funcs = crypto_funcs;
    request->handler = wifi_mesh_ie_crypto_funcs_set_progress;

    return ieee80211_ioctl(request);
}
