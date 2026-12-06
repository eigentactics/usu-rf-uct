/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t TXBUF_START;
extern uint32_t PSDU0_OFFSET;
extern uint32_t ate_rate;
extern uint32_t ate_gi_bit;
extern uint32_t test_tx_rate;

extern uint32_t Plcp0AddrGet(uint32_t);
extern uint32_t ConfAddrGet(uint32_t);
extern void fill_tx_frame(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t);

static inline volatile uint32_t *word_at(uint32_t address)
{
    return (volatile uint32_t *)(uintptr_t)address;
}

static inline uint32_t read_word(const volatile uint32_t *word)
{
    return *word;
}

static inline void write_psdu_word(uint32_t offset, uint32_t value)
{
    uint32_t base = read_word(&PSDU0_OFFSET);
    *word_at(base + offset) = value;
}

uint32_t fill_txdataframe(void *type_arg, void *length_arg,
                          uint32_t word4, uint32_t word8_low,
                          uint32_t word32, uint32_t rate_address,
                          uint32_t gi_address)
{
    uint32_t type = (uint32_t)(uintptr_t)type_arg;
    uint32_t length = (uint32_t)(uintptr_t)length_arg;
    volatile uint32_t *rate_out = word_at(rate_address);
    volatile uint32_t *gi_out = word_at(gi_address);
    volatile uint32_t *plcp = word_at(Plcp0AddrGet(10u));
    volatile uint32_t *conf = word_at(ConfAddrGet(10u));
    uint32_t mac_low = *word_at(0x60033040u);
    uint32_t mac_high = *word_at(0x60033044u);
    uint32_t plcp_mode;

    switch (type) {
    case 6:
        *rate_out = 11u;
        *gi_out = 0u;
        plcp_mode = 0u;
        break;
    case 5:
        *rate_out = 11u;
        *gi_out = 0u;
        plcp_mode = 3u;
        break;
    case 4:
        *rate_out = 8u;
        *gi_out = 0u;
        plcp_mode = 0u;
        break;
    case 3:
        *rate_out = 22u;
        *gi_out = 1u;
        plcp_mode = 3u;
        break;
    case 2:
        *rate_out = read_word(&ate_rate);
        *gi_out = read_word(&ate_gi_bit);
        plcp_mode = 3u;
        break;
    case 1:
        *rate_out = read_word(&test_tx_rate);
        *gi_out = 0u;
        plcp_mode = 1u;
        break;
    default:
        *rate_out = 23u;
        *gi_out = 1u;
        plcp_mode = 1u;
        break;
    }

    if (type != 6u)
        length += 40u;

    uint32_t len0 = 0u;
    uint32_t len1 = 0u;
    uint32_t len2 = 0u;
    uint32_t len3 = 0u;
    int32_t signed_length = (int32_t)length;

    if (signed_length <= 2048) {
        len0 = length;
    } else if (signed_length <= 3584) {
        len0 = 2048u;
        len1 = length - 2048u;
    } else if (signed_length <= 3840) {
        len0 = 2048u;
        len1 = 1536u;
        len2 = length - 3584u;
    } else if (signed_length <= 4096) {
        len0 = 2048u;
        len1 = 1536u;
        len2 = 256u;
        len3 = length - 3840u;
    }

    uint32_t gi = *gi_out;
    uint32_t txbuf = read_word(&TXBUF_START);
    uint32_t rate = *rate_out;
    fill_tx_frame(10u, rate, length, len0, len1, len2, len3, 0u,
                  0u, txbuf, gi, 0u, 0u, 0u, 0u, 0u, 0u);

    *plcp = (*plcp & 0xf8ffffffu) | (plcp_mode << 24);
    *conf = (*conf & 0xffc00fffu) | 0x00001000u;

    write_psdu_word(0u, type == 6u ? 0x80u : 0x00fa0008u);
    write_psdu_word(4u, word4);
    write_psdu_word(8u, (word8_low & 0xffffu) | (mac_low << 16));
    write_psdu_word(12u, (mac_high << 16) | (mac_low >> 16));
    write_psdu_word(16u, type == 6u ? mac_low : 0u);
    write_psdu_word(20u, type == 6u ? (mac_high & 0xffffu) | 0x5d800000u : 0u);
    write_psdu_word(24u, 0x000a0431u);
    write_psdu_word(28u, 0u);
    write_psdu_word(32u, word32);

    if (type == 6u) {
        uint32_t timing = *word_at(0x6003507cu);
        *conf = (*conf & 0xf0ffffffu) | 0x01000000u;
        *conf = (*conf & 0xffc00fffu) | (((timing & 63u) + 10u) << 12);
    }

    return read_word(&PSDU0_OFFSET) + 36u;
}
