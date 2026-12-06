/*
 * MGM210L022JNF PA calibration tables reconstructed from the DWARF and
 * data in Simplicity SDK 2025.6.1's rail_pa_curves.o.
 * The calibration values originate with Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-License-Identifier: Zlib
 */
#include <stddef.h>
#include <stdint.h>

struct power_segment {
    uint16_t max_level;
    int16_t slope;
    int32_t intercept;
};

enum { SEGMENT_COUNT = 8, PIECEWISE_LINEAR = 0 };

struct power_curve {
    int16_t max_power;
    int16_t min_power;
    struct power_segment segments[SEGMENT_COUNT];
};

struct pa_descriptor {
    uint8_t algorithm;
    uint8_t segment_count;
    uint8_t min_level;
    uint8_t max_level;
    const struct power_curve *curve;
};

struct pa_configuration {
    struct pa_descriptor curves[3];
    uint32_t signature;
    uint16_t pa_voltage_mv;
};

_Static_assert(sizeof(struct power_segment) == 8, "Segment ABI");
_Static_assert(sizeof(struct power_curve) == 68, "Curve ABI");
_Static_assert(offsetof(struct power_curve, segments) == 4, "Segment array offset");
_Static_assert(sizeof(struct pa_descriptor) == 8, "Descriptor ABI");
_Static_assert(offsetof(struct pa_descriptor, curve) == 4, "Curve pointer offset");
_Static_assert(sizeof(struct pa_configuration) == 32, "Configuration ABI");
_Static_assert(offsetof(struct pa_configuration, signature) == 24, "Signature offset");
_Static_assert(offsetof(struct pa_configuration, pa_voltage_mv) == 28, "Voltage offset");

static const struct power_curve RAIL_PiecewiseData0Vbat = {
    .max_power = 200,
    .min_power = -260,
    .segments = {
        {180, 2187, -278405},
        {77, 740, -43289},
        {44, 418, -5245},
        {26, 259, 6835},
        {17, 163, 10581},
        {10, 94, 10330},
        {6, 58, 8737},
        {4, 24, 5747},
    },
};

static const struct power_curve RAIL_PiecewiseData1Vbat = {
    .max_power = 100,
    .min_power = -260,
    .segments = {
        {UINT16_MAX, 0, 0},
        {UINT16_MAX, 0, 0},
        {90, 1779, -109403},
        {33, 419, -351},
        {17, 166, 10115},
        {10, 97, 9948},
        {6, 59, 8440},
        {3, 21, 5037},
    },
};

static const struct power_curve RAIL_PiecewiseData2Vbat = {
    .max_power = 0,
    .min_power = -260,
    .segments = {
        {UINT16_MAX, 0, 0},
        {UINT16_MAX, 0, 0},
        {UINT16_MAX, 0, 0},
        {UINT16_MAX, 0, 0},
        {64, 1560, 54004},
        {44, 688, 48701},
        {23, 242, 31756},
        {12, 65, 17054},
    },
};

const struct pa_configuration RAIL_TxPowerCurvesVbat = {
    .curves = {
        {PIECEWISE_LINEAR, SEGMENT_COUNT, 1, 180, &RAIL_PiecewiseData0Vbat},
        {PIECEWISE_LINEAR, SEGMENT_COUNT, 1, 90, &RAIL_PiecewiseData1Vbat},
        {PIECEWISE_LINEAR, SEGMENT_COUNT, 1, 64, &RAIL_PiecewiseData2Vbat},
    },
    .signature = UINT32_C(0x7e6c932c),
    .pa_voltage_mv = 3300,
};
