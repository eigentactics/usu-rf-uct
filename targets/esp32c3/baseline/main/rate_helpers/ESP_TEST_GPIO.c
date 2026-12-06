/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ini_gpio_val[88];
extern int phy_printf(const char *, ...);
extern void ets_delay_us(uint32_t);
extern void dig_gpio_out(uint8_t, uint8_t, uint8_t);
extern uint32_t dig_gpio_in(uint32_t);
extern void gpio_output_set(uint32_t, uint32_t, uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t ESP_TEST_GPIO(void *settings, void *results)
{
    const volatile alias_u32 *in = settings;
    volatile alias_u32 *out = results;
    volatile alias_u32 *saved = (volatile alias_u32 *)(void *)ini_gpio_val;
    const volatile uint32_t *mux =
        (const volatile uint32_t *)(uintptr_t)0x60009004u;
    uint32_t ret = 0;

    phy_printf("GPIO TEST MODE\n");
    ets_delay_us(10000u);

    for (unsigned pin = 0; pin < 20; ++pin)
        saved[pin] = mux[pin];

    for (unsigned pin = 0; pin < 20; ++pin) {
        unsigned shift = 2u * (pin % 16u);
        uint32_t mode = (in[pin / 16u] >> shift) & 3u;

        switch (mode) {
        case 0:
            gpio_output_set(0u, 0u, 0u, UINT32_C(1) << pin);
            break;
        case 1:
            break;
        case 2:
            dig_gpio_out((uint8_t)pin, 0u, 2u);
            break;
        case 3:
            dig_gpio_out((uint8_t)pin, 1u, 3u);
            break;
        }
    }

    for (unsigned word = 0; word < 2; ++word) {
        uint32_t packed = 0;

        for (unsigned field = 0; field < 16; ++field) {
            /* The sampling pass covers GPIO 0..15 and 16..21; higher fields are skipped
             * without touching the accumulator. */
            unsigned pin = (16u * word + field) & 0xffu;
            unsigned shift = 2u * field;
            uint32_t bits = 0;

            if (pin > 21u)
                continue;
            if (((in[word] >> shift) & 3u) == 1u)
                bits = 2u | (dig_gpio_in(pin) & 0xffu);

            /* a0 retains the accumulator from before the last OR. */
            ret = packed;
            packed |= bits << shift;
        }

        out[word] = packed;
    }

    return ret;
}
