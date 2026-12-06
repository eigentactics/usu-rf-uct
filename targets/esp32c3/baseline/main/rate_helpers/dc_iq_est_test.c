/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;

typedef void (*dc_iq_start_fn)(void *, void *, uint32_t, uint32_t);
typedef uint32_t (*dc_iq_calc_fn)(uint32_t, uint32_t);
typedef uint32_t (*dc_iq_finish_fn)(uint32_t);

static inline void **dc_iq_phy_table(void)
{
    return *(void **volatile *)&g_phyFuns;
}

static inline void *dc_iq_phy_slot(void **table, unsigned index)
{
    return ((void *volatile *)table)[index];
}

static inline uint32_t dc_iq_div(uint32_t numerator, uint32_t denominator)
{
    int32_t n = (int32_t)numerator;
    int32_t d = (int32_t)denominator;

    /* RISC-V DIV defines both cases that C signed division does not. */
    if (d == 0)
        return UINT32_MAX;
    if (n == INT32_MIN && d == -1)
        return numerator;
    return (uint32_t)(n / d);
}

static inline uint32_t dc_iq_nonnegative(uint32_t value)
{
    return (int32_t)value < 0 ? 0u : value;
}

uint32_t dc_iq_est_test(void *arg0, void *arg1, uint32_t estimate_addr,
                       uint32_t raw_addr)
{
    volatile uint32_t *const estimate =
        (volatile uint32_t *)(uintptr_t)estimate_addr;
    volatile uint32_t *const raw = (volatile uint32_t *)(uintptr_t)raw_addr;
    volatile const uint32_t *const regs =
        (volatile const uint32_t *)(uintptr_t)0x6000615cu;

    ((dc_iq_start_fn)dc_iq_phy_slot(dc_iq_phy_table(), 65))(
        arg0, arg1, estimate_addr, raw_addr);

    uint32_t divisor = (uint32_t)(uintptr_t)arg1 + 1u;
    uint32_t i = dc_iq_div((uint32_t)((int32_t)regs[0] >> 6), divisor);
    estimate[0] = i;
    uint32_t q = dc_iq_div((uint32_t)((int32_t)regs[1] >> 6), divisor);
    estimate[1] = q;

    uint32_t total = regs[2];
    uint32_t i_power = regs[3];
    uint32_t q_power = regs[4];

    uint32_t i_sq = i * i;
    uint32_t q_sq = q * q;
    uint32_t total_ac = (dc_iq_div(total, divisor) << 3) - (i_sq + q_sq);
    uint32_t i_ac = (dc_iq_div(i_power, divisor) << 2) - i_sq;
    uint32_t q_ac = (dc_iq_div(q_power, divisor) << 2) - q_sq;

    uint32_t result = ((dc_iq_calc_fn)dc_iq_phy_slot(dc_iq_phy_table(), 70))(
        dc_iq_nonnegative(total_ac), 0u);
    raw[0] = result;
    estimate[2] = (uint32_t)((int32_t)(result + 8u) >> 4);

    result = ((dc_iq_calc_fn)dc_iq_phy_slot(dc_iq_phy_table(), 70))(
        dc_iq_nonnegative(i_ac), 0u);
    raw[1] = result;

    result = ((dc_iq_calc_fn)dc_iq_phy_slot(dc_iq_phy_table(), 70))(
        dc_iq_nonnegative(q_ac), 0u);
    void **table = dc_iq_phy_table();
    raw[2] = result;
    return ((dc_iq_finish_fn)dc_iq_phy_slot(table, 66))(result);
}
