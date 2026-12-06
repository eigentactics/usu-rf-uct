/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_le_v9_error_print(void);

extern void rw_le_v9_rxstat_unpack_adv(
    uint32_t descriptor,
    uint32_t *out24, uint32_t *out36, uint32_t *out40,
    uint32_t *out44, uint32_t *out60, uint32_t *out28,
    uint32_t *out52, uint32_t *out48, uint32_t *out32,
    uint32_t *out56);

extern void rw_le_v9_set_rxundone(uint32_t descriptor);

extern uint32_t rw_le_v9_rx_phyinfo(
    uint32_t descriptor, uint32_t buffer,
    uint32_t *out64, uint32_t *out68, uint32_t *out72,
    uint32_t *out76);

extern uint32_t type_ep_polling;
extern uint32_t len_ep_polling;
extern uint32_t crc_ep_polling;
extern uint32_t time_ep_polling;
extern uint32_t priv_ep_polling;
extern uint32_t cp_polling;
extern uint32_t total_p_polling;
extern uint32_t total_rssi_polling;
extern uint32_t total_inband_polling;
extern uint32_t total_fullband_polling;
extern uint32_t total_gain_polling;

static void polling_add(volatile uint32_t *counter, uint32_t value)
{
    *counter += value;
}

static uint32_t polling_signed_low_byte(uint32_t word)
{
    return ((word & UINT32_C(0xff)) ^ UINT32_C(0x80)) - UINT32_C(0x80);
}

uint32_t rw_le_v9_rx_per_syncw_service_polling(void)
{
    /* Output words at original stack offsets 24 through 76, reused
       without clearing between descriptors. */
    enum {
        W24, W28, W32, W36, W40, W44, W48,
        W52, W56, W60, W64, W68, W72, W76, WORD_COUNT
    };
    uint32_t out[WORD_COUNT] = {0};

    /* The original epilogue returns a0 as left by the last call. */
    uint32_t result = rw_le_v9_error_print();

    for (uint32_t i = 0; i < 2; ++i) {
        const uint32_t descriptor = UINT32_C(0x3fcd02c0) + i * 0x20u;
        const uint32_t buffer = UINT32_C(0x3fcd0b00) + i * 0x400u;

        if ((*(volatile const uint32_t *)(uintptr_t)descriptor &
             UINT32_C(0x8000)) == 0)
            continue;

        rw_le_v9_rxstat_unpack_adv(
            descriptor, &out[W24], &out[W36], &out[W40], &out[W44],
            &out[W60], &out[W28], &out[W52], &out[W48], &out[W32],
            &out[W56]);
        rw_le_v9_set_rxundone(descriptor);
        result = rw_le_v9_rx_phyinfo(
            descriptor, buffer, &out[W64], &out[W68], &out[W72], &out[W76]);

        if (out[W32] != 0)
            continue;

        int accumulate = 0;
        if (out[W48] != 0) {
            polling_add(&type_ep_polling, 1);
        } else if (out[W52] != 0) {
            polling_add(&len_ep_polling, 1);
        } else if (out[W28] != 0) {
            polling_add(&crc_ep_polling, 1);
            accumulate = 1;
        } else if (out[W40] != 0) {
            polling_add(&time_ep_polling, 1);
        } else if (out[W36] != 0) {
            polling_add(&priv_ep_polling, 1);
        } else {
            polling_add(&cp_polling, 1);
            accumulate = 1;
        }

        polling_add(&total_p_polling, 1);
        if (accumulate) {
            polling_add(&total_rssi_polling, polling_signed_low_byte(out[W56]));
            polling_add(&total_inband_polling, polling_signed_low_byte(out[W68]));
            polling_add(&total_fullband_polling, polling_signed_low_byte(out[W72]));
            polling_add(&total_gain_polling, out[W76]);
        }
    }

    return result;
}
