/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "wapi/crypto_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

extern int wapi_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

/*
 * The retail entry takes six arguments (a0-a5): the WAPI state, the signed
 * data, its length, the USK/MSK key id, the received MIC and the message
 * label for the log ("1/2", "3/3").
 */
int wapi_check_mic_rv32(uint8_t *state, uint8_t *data, uint32_t data_len,
                        uint32_t key_id, const uint8_t *expected_mic,
                        const char *log_context)
    __asm__("wapi_check_mic");

int wapi_check_mic_rv32(uint8_t *state, uint8_t *data, uint32_t data_len,
                        uint32_t key_id, const uint8_t *expected_mic,
                        const char *log_context)
{
    if (key_id > 1u) {
        wifi_log(1u, 4u, 1u, "WAPI: %s: Invalid key id.", log_context);
        return -1;
    }

    if (wpa_crypto_funcs.hmac_sha256_vector == NULL)
        return -2;

    const uint8_t *segments[1] = { data };
    const size_t lengths[1] = { data_len };
    _Alignas(16) uint8_t mic[20];

    (void)wpa_crypto_funcs.hmac_sha256_vector(state + 44u + 96u * key_id, 16u, 1u,
                                              segments, lengths, mic);

    if (wapi_memcmp(mic, expected_mic, sizeof mic) == 0)
        return 0;

    wifi_log(1u, 4u, 1u, "WAPI: %s: MIC check failure.", log_context);
    return -1;
}
