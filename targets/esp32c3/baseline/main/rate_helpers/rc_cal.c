/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "phy/phy_param.h"
extern uint16_t wifi_ht20, wifi_ht40;

/* Word-sized ABI declarations for the calls in the original. */
extern uint32_t get_rc_dout(uint32_t);
extern double __floatsidf(int32_t);
extern double __divdf3(double, double);
extern double __subdf3(double, double);
extern int32_t __fixdfsi(double);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static int32_t rc_div(int32_t numerator, uint16_t denominator)
{
    /* RV32 signed DIV returns -1 for a zero divisor. */
    return denominator ? numerator / (int32_t)denominator : -1;
}

static uint8_t rc_clamp(int16_t value)
{
    if (value > 63)
        return 63;
    if (value < 2)
        return 2;
    return (uint8_t)value;
}

static uint32_t rc_cal_body(uint32_t incoming_a0) __asm__("rc_cal_body")
    __attribute__((used, noipa));

static uint32_t rc_cal_body(uint32_t incoming_a0)
{
    volatile uint8_t *const param = PHY_PARAM_BYTES;
    volatile alias_u32 *const flags =
        (volatile alias_u32 *)&phy_param.param_flag;
    const uint32_t done = UINT32_C(0x00800000);

    if (*flags & done)
        return incoming_a0;

    uint16_t ht20 = 190;
    uint16_t ht40 = 410;
    if (param[798] != 0) {
        ht20 = wifi_ht20;
        ht40 = wifi_ht40;
    }

    uint32_t dout = get_rc_dout(param[offsetof(struct phy_param, init_data_param[1])]);
    param[offsetof(struct phy_param, rc_dout)] = (uint8_t)dout;
    int32_t scaled = (int32_t)((dout + UINT32_C(56)) * UINT32_C(82));

    param[offsetof(struct phy_param, rc_wifi[0])] = rc_clamp((int16_t)(scaled / 190 - 8));
    param[offsetof(struct phy_param, rc_wifi[1])] = rc_clamp((int16_t)(rc_div(scaled, ht20) - 8));
    param[offsetof(struct phy_param, rc_wifi[2])] = rc_clamp((int16_t)(scaled / 410 - 8));
    param[offsetof(struct phy_param, rc_wifi[3])] = rc_clamp((int16_t)(rc_div(scaled, ht40) - 8));

    double scaled_d = __floatsidf(scaled);
    int16_t first = (int16_t)__fixdfsi(
        __subdf3(__divdf3(scaled_d, 260.0), 8.0));
    int16_t common = (int16_t)(scaled / 312 - 8);
    int32_t result = __fixdfsi(
        __subdf3(__divdf3(scaled_d, 156.0), 8.0));

    param[offsetof(struct phy_param, rc_bt[0])] = rc_clamp(first);
    param[offsetof(struct phy_param, rc_bt[1])] = rc_clamp(common);
    param[offsetof(struct phy_param, rc_bt[2])] = rc_clamp((int16_t)result);
    param[offsetof(struct phy_param, rc_bt[3])] = rc_clamp(common);

    *flags = *flags | done;
    return (uint32_t)result;
}

__attribute__((naked, noipa))
uint32_t rc_cal(void)
{
    /* The original early exit returns the incoming a0 unchanged. */
    __asm__("tail rc_cal_body");
}
