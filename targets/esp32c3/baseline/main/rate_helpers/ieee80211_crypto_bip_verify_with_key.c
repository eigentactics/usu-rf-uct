/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t *g_osi_funcs_p;
extern uint8_t wpa_crypto_funcs[];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Use non-builtin C names to retain the external memory calls. */
extern void *bip_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *bip_memset(void *, int, size_t) __asm__("memset");
extern int bip_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint8_t *bip_data_ptr __attribute__((__may_alias__));
typedef uint16_t bip_halfword __attribute__((__may_alias__));
typedef void *(*bip_zalloc_fn)(size_t) __attribute__((__may_alias__));
typedef void (*bip_free_fn)(void *) __attribute__((__may_alias__));
typedef int (*bip_cmac_fn)(const uint8_t *, const uint8_t *, size_t,
                           uint8_t *) __attribute__((__may_alias__));
typedef int (*bip_gmac_fn)(const uint8_t *, size_t, const uint8_t *, size_t,
                           const uint8_t *, size_t,
                           uint8_t *) __attribute__((__may_alias__));

static int bip_key_id(const uint8_t *mmie)
{
    return (int)mmie[2] | ((int)mmie[3] << 8);
}

int ieee80211_crypto_bip_verify_with_key(uint8_t *rx, uint8_t *key,
                                        uint32_t cipher)
{
    if (key == NULL)
        return 258;

    const size_t mic_len = cipher == 9 ? 8 : 16;
    const uint8_t *const link = *(const bip_data_ptr *)(rx + 4);
    const size_t body_len = *(const bip_halfword *)(rx + 22);
    const uint8_t *const frame = *(const bip_data_ptr *)(link + 4);

    if (body_len < mic_len + 12)
        return 260;

    const uint8_t *const body = frame + 24;
    const uint8_t *const mmie = body + (body_len - mic_len - 10);
    if (mmie[0] != 76 || mmie[1] != mic_len + 8)
        return -1;

    const uint8_t *const ipn = mmie + 4;
    int delta = 0;
    for (int i = 5; i >= 0; --i) {
        delta = (int)ipn[i] - (int)key[2 + i];
        if (delta != 0)
            break;
    }
    if (delta <= 0) {
        wifi_log(1, 32, 4, "NAN BIP replay detected (key_id=%d)",
                 bip_key_id(mmie));
        return -1;
    }

    const size_t aad_len = body_len + 20;
    bip_zalloc_fn zalloc = *(const bip_zalloc_fn *)(g_osi_funcs_p + 372);
    uint8_t *aad = zalloc(aad_len);
    if (aad == NULL)
        return 257;

    aad[0] = frame[0];
    aad[1] = frame[1] & 0xc7u;
    bip_memcpy(aad + 2, frame + 4, 18);

    const size_t copy_len = *(const bip_halfword *)(rx + 22) - mic_len;
    void *copied_body = bip_memcpy(aad + 20, body, copy_len);
    if ((frame[0] & 0xf0u) == 0x80u)
        bip_memset(copied_body, 0, 8);

    uint8_t mic[16];
    int result;

    if (cipher == 9) {
        bip_cmac_fn cmac = *(const bip_cmac_fn *)(wpa_crypto_funcs + 24);
        result = cmac(key + 8, aad, aad_len, mic);
    } else {
        uint8_t nonce[12];
        bip_memcpy(nonce, frame + 10, 6);
        bip_gmac_fn gmac = *(const bip_gmac_fn *)(wpa_crypto_funcs + 36);
        for (size_t i = 0; i < 6; ++i)
            nonce[6 + i] = key[7 - i];

        result = gmac(key + 8, cipher == 14 ? 32 : 16,
                      nonce, sizeof nonce, aad, aad_len, mic);
    }

    if (result != 0) {
        wifi_log(1, 32, 1, "NAN BIP MIC computation failed (res=%d)", result);
    } else if (bip_memcmp(mic, mmie + 10, mic_len) != 0) {
        wifi_log(1, 32, 1, "NAN BIP MIC mismatch (key_id=%d)",
                 bip_key_id(mmie));
        result = -1;
    } else {
        bip_memcpy(key + 2, ipn, 6);
    }

    bip_free_fn release = *(const bip_free_fn *)(g_osi_funcs_p + 176);
    release(aad);
    return result;
}
