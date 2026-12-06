/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind_v9;

extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t address, uint32_t time);
extern void rw_le_v9_kick_start(uint32_t argument);
extern uint32_t rw_le_v9_get_rxdone(uint32_t address);
extern uint32_t rw_le_v9_set_rxundone(uint32_t address);

static inline volatile uint32_t *word_at(uint32_t address)
{
    return (volatile uint32_t *)(uintptr_t)address;
}

static inline uint32_t refresh_rx(uint32_t address,
                                  volatile uint32_t *count,
                                  volatile uint32_t *sum,
                                  volatile int8_t *maximum,
                                  volatile int8_t *minimum)
{
    uint32_t done = rw_le_v9_get_rxdone(address);
    if (done == 0)
        return done;

    uint32_t status = *word_at(address);
    (void)*word_at(address + 4u);

    if (((status >> 16) & 0xffu) == 0) {
        uint32_t n = *count + 1u;
        *count = n;

        uint32_t sample_byte = (*word_at(address + 4u) >> 16) & 0xffu;
        int32_t sample = (int32_t)sample_byte;
        if (sample >= 128)
            sample -= 256;

        if (n <= 1u) {
            *maximum = (int8_t)sample;
            *minimum = (int8_t)sample;
            *sum = (uint32_t)sample;
        } else {
            *sum = *sum + (uint32_t)sample;
            if (*maximum < sample)
                *maximum = (int8_t)sample;
            if (*minimum > sample)
                *minimum = (int8_t)sample;
        }
    }

    return rw_le_v9_set_rxundone(address);
}

uint32_t rw_le_pq_master_refresh(uint32_t control_address,
                                 uint32_t unused,
                                 uint32_t count_address,
                                 uint32_t sum_address,
                                 uint32_t maximum_address,
                                 uint32_t minimum_address)
{
    (void)unused;

    if ((*word_at(0x60031014u) & 0x20u) != 0) {
        volatile uint32_t *ack = word_at(0x60031018u);
        *ack = *ack | 0x20u;

        volatile uint32_t *control = word_at(control_address);
        *control = *control & ~UINT32_C(0x38);
        evt_refresh_ind_v9 = 1u;

        uint32_t clock = rw_le_v9_get_clkn();
        rw_le_v9_set_rawstp_et(0x3fcd0100u,
                              (clock + 2u) & 0x0ffffffeu);
        rw_le_v9_kick_start(0u);
    }

    volatile uint32_t *count = word_at(count_address);
    volatile uint32_t *sum = word_at(sum_address);
    volatile int8_t *maximum = (volatile int8_t *)(uintptr_t)maximum_address;
    volatile int8_t *minimum = (volatile int8_t *)(uintptr_t)minimum_address;

    (void)refresh_rx(0x3fcd02c0u, count, sum, maximum, minimum);
    return refresh_rx(0x3fcd02e0u, count, sum, maximum, minimum);
}
