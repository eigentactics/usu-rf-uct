/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void esp_wifi_auth_done_internal(void);

typedef uint32_t state_word_t __attribute__((__may_alias__));

static const char *cipher_name(uint32_t cipher)
{
    switch (cipher) {
    case 1:
        return "NONE";
    case 1024:
        return "SMS4";
    default:
        return "UNKNOWN";
    }
}

void wapi_supplicant_key_neg_complete(uint8_t *state, uint32_t peer_addr)
{
    const uint8_t *peer = (const uint8_t *)(uintptr_t)peer_addr;
    const char *ptk = cipher_name(*(const state_word_t *)(state + 372));
    int b0 = peer[0];
    int b1 = peer[1];
    int b2 = peer[2];
    int b3 = peer[3];
    int b4 = peer[4];
    int b5 = peer[5];
    const char *gtk = cipher_name(*(const state_word_t *)(state + 376));

    wifi_log(1u, 4u, 3u, "WAPI negotiation completion with %02x:%02x:%02x:%02x:%02x:%02x [PTK=%s GTK=%s]", b0, b1, b2, b3, b4, b5, ptk, gtk);
    *(state_word_t *)(state + 4) = 0;
    esp_wifi_auth_done_internal();
    *(state_word_t *)(state + 368) = 0;
}
