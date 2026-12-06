/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uint32_t *ConfAddrGet(uint32_t);
extern void tx_add_pocketnum(void);
extern uint32_t tx_data_frame(uint32_t);

/* The original preserves the value left in a0 by the last delay call. */
extern uint32_t ets_delay_us(uint32_t);

extern uint32_t tx_pocket_num;
extern uint16_t rx_ack_num;

typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint32_t mmio_read32(uintptr_t address)
{
    return *(volatile uint32_t *)address;
}

uint32_t tx_ack_start(void *attempt_arg, void *length_arg, uint32_t config,
                      uint32_t delay_count, uint32_t result_address)
{
    const uint32_t attempts = (uint32_t)(uintptr_t)attempt_arg;
    uint32_t length = (uint32_t)(uintptr_t)length_arg;
    volatile uint32_t *const result =
        (volatile uint32_t *)(uintptr_t)result_address;
    volatile uint32_t *const descriptor = ConfAddrGet(10);
    uint32_t a0 = (uint32_t)(uintptr_t)descriptor;

    *(volatile alias_u16 *)&tx_pocket_num = 0;
    (void)mmio_read32(0x6001c018u);
    *descriptor = (*descriptor & 0xf0ffffffu) | ((config & 15u) << 24);

    uint32_t bitmap = 0;
    uint16_t count = 0;
    int32_t sum = 0;
    int32_t later_sum = 0;
    int32_t minimum = 0;
    int32_t maximum = -1280;
    int32_t later_minimum = 0;
    int32_t later_maximum = -1280;

    for (uint32_t i = 0; i < attempts; ++i) {
        tx_add_pocketnum();

        if (length == 0)
            length = ((mmio_read32(0x6003507cu) & 15u) + 1u) * 8u;

        *descriptor = (*descriptor & 0xffc00fffu) |
                      ((length << 12) & 0x003ff000u);

        a0 = tx_data_frame(50000u) & 0xff000000u;
        if (a0 == 0) {
            uint32_t top_byte = mmio_read32(0x600330acu) >> 24;
            int32_t sample = (int32_t)(top_byte ^ 128u) - 128;
            a0 = (uint16_t)sample;

            if (sample < minimum)
                minimum = sample;
            if (sample > maximum)
                maximum = sample;
            sum = (int16_t)(sum + (int32_t)a0);

            if (i < 32u)
                bitmap |= UINT32_C(1) << i;

            volatile uint16_t *const ack_count = &rx_ack_num;
            *ack_count = (uint16_t)(*ack_count + 1u);
            count = (uint16_t)(count + 1u);

            if (count > 4u) {
                if (sample < later_minimum)
                    later_minimum = sample;
                if (sample > later_maximum)
                    later_maximum = sample;
                later_sum = (int16_t)(later_sum + (int32_t)a0);
            }
        }

        for (uint32_t j = 0; j != delay_count; ++j)
            a0 = ets_delay_us(1000u);
    }

    int32_t average = 0;
    if (count >= 10u) {
        average = (int16_t)((later_sum * 10) / ((int32_t)count - 4));
        minimum = later_minimum;
        maximum = later_maximum;
    } else if (count != 0) {
        average = (int16_t)((sum * 10) / (int32_t)count);
    } else {
        minimum = 0;
        maximum = -1280;
    }

    result[2] = (uint32_t)average;
    result[1] = count;
    result[3] = (uint32_t)maximum;
    result[4] = (uint32_t)minimum;
    result[0] = bitmap;
    return a0;
}
