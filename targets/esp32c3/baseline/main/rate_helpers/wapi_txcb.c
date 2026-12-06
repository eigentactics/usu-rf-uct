/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern void *gWapiSm;
extern bool esp_wifi_sta_is_running_internal(void);
extern void wapi_supplicant_key_neg_complete(void *, const uint8_t *, int);

/* Keep the external call even when the compiler inlines ordinary memcpy. */
extern void *wapi_copy(void *, const void *, size_t) __asm__("memcpy");

typedef int (*get_bssid_fn)(void *, uint8_t *);
typedef int (*set_key_fn)(void *, int, const uint8_t *, int, int,
                          const uint8_t *, size_t, const uint8_t *, size_t);

struct __attribute__((__may_alias__)) wapi_callbacks {
    uint32_t unused;
    set_key_fn set_key;
    get_bssid_fn get_bssid;
};

typedef const struct wapi_callbacks *callback_ptr
    __attribute__((__may_alias__));
typedef uint32_t state_word __attribute__((__may_alias__));

void wapi_txcb(uint8_t *unused)
{
    static const uint8_t initial_seq[17] = {
        0x36, 0x5c, 0x36, 0x5c, 0x36, 0x5c, 0x36, 0x5c,
        0x36, 0x5c, 0x36, 0x5c, 0x36, 0x5c, 0x36, 0x5c,
        0x00
    };
    uint8_t *sm = gWapiSm;

    (void)unused;
    if (!esp_wifi_sta_is_running_internal())
        return;

    _Alignas(16) uint8_t local[32];
    uint8_t *key = sm + 336;

    wapi_copy(local + 16, initial_seq, 16);
    for (unsigned i = 8; i < 14; ++i)
        local[i] = 0xff;

    const struct wapi_callbacks *cb = *(callback_ptr *)sm;
    cb->get_bssid(sm, local);

    for (unsigned i = 0; i < 8; ++i) {
        uint8_t hi = key[15 - i];
        uint8_t lo = key[i];
        key[i] = hi;
        key[15 - i] = lo;

        hi = key[31 - i];
        lo = key[16 + i];
        key[16 + i] = hi;
        key[31 - i] = lo;
    }

    cb = *(callback_ptr *)sm;
    int alg = *(const state_word *)(sm + 376) == 1024u ? 4 : 0;
    int key_index = (int)*(const state_word *)(sm + 220);
    cb->set_key(sm, alg, local + 8, key_index, 1, local + 16, 16, key, 32);

    wapi_supplicant_key_neg_complete(sm, local, 1);
}
