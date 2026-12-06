/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern const uint8_t *g_osi_funcs_p;
extern uint8_t wpa_crypto_funcs[];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* The RV32 ABI fields and table slots are naturally aligned. */
typedef uint16_t __attribute__((__may_alias__)) abi_u16;
typedef uint8_t * __attribute__((__may_alias__)) abi_byte_ptr;
typedef void *(*abi_zalloc_fn)(size_t) __attribute__((__may_alias__));
typedef void (*abi_free_fn)(void *) __attribute__((__may_alias__));
typedef int (*abi_cmac_fn)(const uint8_t *, const uint8_t *, size_t,
                           uint8_t *) __attribute__((__may_alias__));
typedef int (*abi_gmac_fn)(const uint8_t *, size_t, const uint8_t *, size_t,
                           const uint8_t *, size_t,
                           uint8_t *) __attribute__((__may_alias__));

int ieee80211_crypto_bip_encrypt_with_key(uint8_t *packet, uint8_t *key,
                                         uint16_t key_id, uint32_t cipher)
{
    if (key == NULL)
        return 258;

    /* Keep the retail calls even when the copy or fill size is constant. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    void *(*volatile fill)(void *, int, size_t) = memset;

    const size_t mic_len = cipher == 9 ? 8 : 16;
    uint8_t *descriptor = *(abi_byte_ptr *)(packet + 4);
    uint8_t *frame = *(abi_byte_ptr *)(descriptor + 4);
    abi_u16 *body_len = (abi_u16 *)(packet + 22);
    uint16_t old_len = *body_len;
    uint8_t *body = frame + 24;
    uint8_t *mmie = body + old_len;
    uint8_t *ipn = key + 2;
    const uint8_t *key_bytes = key + 8;

    *body_len = (uint16_t)(old_len + 10 + mic_len);
    mmie[0] = 76;
    mmie[1] = (uint8_t)(mic_len + 8);
    mmie[2] = (uint8_t)key_id;
    mmie[3] = (uint8_t)(key_id >> 8);

    for (size_t i = 0; i < 6; ++i) {
        ipn[i] = (uint8_t)(ipn[i] + 1);
        if (ipn[i] != 0)
            break;
    }
    copy(mmie + 4, ipn, 6);

    abi_zalloc_fn zalloc = *(const abi_zalloc_fn *)(g_osi_funcs_p + 372);
    uint8_t *aad = zalloc((size_t)*body_len + 20);
    if (aad == NULL)
        return 257;

    aad[0] = frame[0];
    aad[1] = (uint8_t)(frame[1] & 0xc7);
    copy(aad + 2, frame + 4, 18);

    void *aad_body = copy(aad + 20, body, (size_t)*body_len - mic_len);
    if ((frame[0] & 0xf0) == 0x80)
        aad_body = fill(aad_body, 0, 8);

    size_t aad_len = (size_t)((uintptr_t)aad_body + *body_len -
                              (uintptr_t)aad);
    uint8_t mic[16];
    int result;

    if (cipher == 9) {
        abi_cmac_fn cmac = *(const abi_cmac_fn *)(wpa_crypto_funcs + 24);
        result = cmac(key_bytes, aad, aad_len, mic);
    } else {
        uint8_t nonce[12];
        copy(nonce, frame + 10, 6);
        abi_gmac_fn gmac = *(const abi_gmac_fn *)(wpa_crypto_funcs + 36);
        for (size_t i = 0; i < 6; ++i)
            nonce[6 + i] = ipn[5 - i];
        result = gmac(key_bytes, cipher == 14 ? 32 : 16,
                      nonce, sizeof nonce, aad, aad_len, mic);
    }

    if (result == 0) {
        copy(mmie + 10, mic, mic_len);
    } else {
        wifi_log(1u, 64u, 1u, "BIP MIC computation failed (key_id=%d res=%d)",
                 (int)key_id, result);
    }

    abi_free_fn release = *(const abi_free_fn *)(g_osi_funcs_p + 176);
    release(aad);
    return result;
}
