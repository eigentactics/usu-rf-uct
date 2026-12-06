/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern float __floatsisf(int32_t);
extern float __divsf3(float, float);
extern double __extendsfdf2(float);
extern double __adddf3(double, double);
extern float __truncdfsf2(double);
extern double phy_phase_atan(double) __asm__("atan");

uint32_t phy_get_sig_phase(uint32_t x_bits, uint32_t y_bits)
{
    const int32_t x = (int32_t)x_bits;
    const int32_t y = (int32_t)y_bits;
    float numerator;
    float denominator;
    double offset;

    if (x == 0 || y == 0)
        return 0;

    if ((x < 0) == (y < 0)) {
        numerator = __floatsisf(y);
        denominator = __floatsisf(x);
        offset = x < 0 ? 0x1.921ff2p+1 : 0.0;
    } else {
        numerator = -__floatsisf(x);
        denominator = __floatsisf(y);
        offset = x < 0 ? 0x1.921ff2p+0 : 0x1.2d97f6p+2;
    }

    float ratio = __divsf3(numerator, denominator);
    double angle = phy_phase_atan(__extendsfdf2(ratio));
    if (offset != 0.0)
        angle = __adddf3(angle, offset);

    union {
        float value;
        uint32_t bits;
    } result;
    result.value = __truncdfsf2(angle);
    return result.bits;
}
