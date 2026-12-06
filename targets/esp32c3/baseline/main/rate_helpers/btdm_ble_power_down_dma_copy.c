/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lc_mem_addr[];
extern uint8_t bb_mem_addr[];
extern uint8_t bb_agc_mem_addr[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

extern void ble_deepsleep_reset_lc_bb_reg(void);
extern void ble_deepsleep_recover_hw_reg(void);
extern void ble_deepsleep_recover_hw_logic(void);

typedef uint32_t alias_word __attribute__((__may_alias__));
typedef void (*dma_copy_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*void_fn)(void);
typedef uint32_t (*word_fn)(void);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

#define LOAD_WORD(symbol) (*(const alias_word *)(const void *)(symbol))
#define MMIO32(address) (*(volatile uint32_t *)(uintptr_t)(address))
#define DMA_COPY(address, buffer, count, direction) \
    ((dma_copy_fn)r_osi_funcs_p[55])((address), LOAD_WORD(buffer), \
                                    (count), (direction))

__attribute__((section(".iram1.6")))
uint32_t btdm_ble_power_down_dma_copy(uint32_t save)
{
    uint32_t value;

    if (save != 0) {
        DMA_COPY(0x60031000u, lc_mem_addr, 225u, 1u);
        DMA_COPY(0x60011000u, bb_mem_addr, 56u, 1u);
        DMA_COPY(0x60011800u, bb_agc_mem_addr, 45u, 1u);

        while ((MMIO32(0x60042000u) & 0x80u) == 0u) {
        }

        return ((word_fn)r_osi_funcs_p[53])();
    }

    ((void_fn)r_osi_funcs_p[54])();
    ble_deepsleep_reset_lc_bb_reg();
    ble_deepsleep_recover_hw_reg();

    DMA_COPY(0x60031000u, lc_mem_addr, 225u, 0u);
    DMA_COPY(0x60011000u, bb_mem_addr, 56u, 0u);
    ble_deepsleep_recover_hw_logic();
    DMA_COPY(0x60011800u, bb_agc_mem_addr, 45u, 0u);

    value = (((word_fn)r_osi_funcs_p[34])() & 0x003fffffu) | 0x80000000u;
    MMIO32(0x60031178u) = value;

    value = (((word_fn)r_osi_funcs_p[34])() & 0x003fffffu) | 0x80000000u;
    MMIO32(0x6003117cu) = value;

    if (MMIO32(0x6003100cu) == 0u)
        return ((assert_fn)r_plf_funcs_p[2])(0u, "arch_main.c", 969u);

    return value;
}
