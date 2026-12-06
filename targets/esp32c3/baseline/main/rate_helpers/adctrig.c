/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern int phy_printf(const char *, ...);
extern void ets_delay_us(uint32_t);
extern void tx_a_frame_trig(void);
extern void tx_a_frame(uint32_t);

uint32_t adctrig(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
                 uint32_t);

/*
 * The public declaration lists six arguments, but the machine code also
 * consumes incoming a6, a7, and the word at 0(sp). Forward the entry state
 * unchanged so the C body receives all nine words in their RV32 ABI locations.
 */
__asm__(
    ".pushsection .text.adctrig,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl adctrig\n"
    ".type adctrig, @function\n"
    "adctrig:\n"
    "tail adctrig_body\n"
    ".size adctrig, .-adctrig\n"
    ".popsection\n"
);

#define ADC_CTRL   (*(volatile uint32_t *)(uintptr_t)0x60033d5cu)
#define ADC_STATUS (*(volatile uint32_t *)(uintptr_t)0x60033d60u)
#define SYS_CTRL   (*(volatile uint32_t *)(uintptr_t)0x600c1020u)
#define PHY_CTRL   (*(volatile uint32_t *)(uintptr_t)0x6001c02cu)

static inline void phy_set_byte(uint32_t value)
{
    PHY_CTRL = (PHY_CTRL & 0x00ffffffu) | (value << 24);
}

static inline void phy_set_and_enable(uint32_t value)
{
    phy_set_byte(value);
    PHY_CTRL |= 0x00800000u;
}

static inline void phy_set_value(uint32_t value)
{
    ((void (*)(uint32_t, uint32_t, uint32_t))g_phyFuns[115])(
        0u, 1u, (uint16_t)value);
}

static uint32_t adctrig_body(uint32_t count, uint32_t selector,
                            uint32_t arg2, uint32_t arg3,
                            uint32_t arg4, uint32_t mode,
                            uint32_t first, uint32_t second,
                            uint32_t dwell_word)
    __asm__("adctrig_body") __attribute__((used, noinline));

static uint32_t adctrig_body(uint32_t count, uint32_t selector,
                            uint32_t arg2, uint32_t arg3,
                            uint32_t arg4, uint32_t mode,
                            uint32_t first, uint32_t second,
                            uint32_t dwell_word)
{
    uint32_t dwell = (uint16_t)dwell_word;
    uint32_t status_bit;
    uint32_t status_count;

    ADC_CTRL &= 0x7fffffffu;
    ADC_CTRL = ((arg4 & 1u) << 17) + (selector << 28)
             + (((arg3 & 1u) == 0u) ? 0x00010000u : 0u)
             + (arg2 << 20) + count + 1u;

    SYS_CTRL = (SYS_CTRL & ~7u) | 2u;
    SYS_CTRL |= 8u;

    if (mode == 4u) {
        phy_set_and_enable(second);
        ets_delay_us(1u);
    } else if (mode == 5u) {
        phy_set_value(second);
        ets_delay_us(1u);
    }

    ADC_CTRL |= 0x80000000u;

    if (mode == 1u) {
        phy_set_and_enable(first);
    } else if (mode == 3u) {
        phy_set_and_enable(second);
        ets_delay_us(dwell);
    } else if (mode == 10u && selector == 0u) {
        tx_a_frame_trig();
        ets_delay_us(dwell);
    }

    if (selector == 0u) {
        ADC_CTRL |= 0x00080000u;
        ADC_CTRL &= ~0x00080000u;
    }

    if (mode == 2u || mode == 3u)
        phy_set_and_enable(first);

    while ((ADC_CTRL & 0x00040000u) == 0u) {
        if (mode == 4u) {
            phy_set_byte(first);
            ets_delay_us(dwell);
            phy_set_byte(second);
            ets_delay_us(dwell);
        } else if (mode == 5u) {
            phy_set_value(first);
            ets_delay_us(dwell);
            phy_set_value(second);
            ets_delay_us(dwell);
        }

        if (selector == 5u || selector == 6u) {
            ((void (*)(void))g_phyFuns[4])();
            ets_delay_us(1000u);
            tx_a_frame(10u);
            ((void (*)(void))g_phyFuns[5])();
        }
    }

    SYS_CTRL &= ~7u;
    ets_delay_us(1000u);

    status_bit = (ADC_STATUS >> 14) & 1u;
    status_count = ADC_STATUS & 0x3fffu;
    if (count + 1u != ((status_bit << 14) | status_count) && arg4 == 0u) {
        return (uint32_t)phy_printf(
            "fail: 0x%x,0x%x,0x%x,0x%x,0x%x\n",
            (unsigned)count, (unsigned)selector, (unsigned)arg2,
            (unsigned)arg3, 0u);
    }

    status_count = ADC_STATUS & 0x3fffu;
    ADC_CTRL &= 0x7fffffffu;
    phy_printf("0x%x,0x%x,0x%x,0x%x\n",
               (unsigned)status_count, (unsigned)status_bit,
               0x3fcb0000u, 0x10000u);

    return (uint32_t)phy_printf(
        "%d,%d,%d,%d,%d,%d,%d,%d,%d\n",
        (int32_t)count, (int32_t)selector, (int32_t)arg2, (int32_t)arg3,
        (int32_t)arg4, (int32_t)mode, (int32_t)first, (int32_t)second,
        (int32_t)dwell_word);
}
