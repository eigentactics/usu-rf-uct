/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_mesh_ps_duty[16];

static uint8_t *load_duty_destination(const uint8_t *p)
{
    uint32_t address = (uint32_t)p[0]
                     | ((uint32_t)p[1] << 8)
                     | ((uint32_t)p[2] << 16)
                     | ((uint32_t)p[3] << 24);
    return (uint8_t *)(uintptr_t)address;
}

uint32_t mesh_ps_set_new_duty(void *source, void *context,
                              uint32_t duty_address, uint32_t type_address)
{
    const uint8_t *src = source;
    const uint8_t *ctx = context;
    uint8_t *duty_out = (uint8_t *)(uintptr_t)duty_address;
    uint8_t *type_out = (uint8_t *)(uintptr_t)type_address;
    uint8_t old_duty;
    uint8_t old_type;
    uint8_t type;
    uint8_t duty;

    if (ctx != 0) {
        old_duty = ctx[1];
        old_type = ctx[2];
    } else {
        old_duty = *duty_out;
        old_type = *type_out;
    }

    type = src[0];
    if ((type & 4u) != 0) {
        duty = src[1];
        if (type == old_type && duty == old_duty)
            return UINT32_MAX;
    } else {
        if (type == old_type && src[2] == old_duty)
            return UINT32_MAX;

        if (ctx == 0) {
            duty = src[2];
        } else {
            duty = 0;
            if ((type & 1u) != 0)
                duty = esp_mesh_ps_duty[15] == 1u
                     ? src[2] : esp_mesh_ps_duty[2];
            if ((type & 0x80u) != 0)
                duty = src[2];
        }
    }

    if (duty == 0 || duty > 100u)
        return UINT32_MAX;

    if (ctx != 0) {
        *load_duty_destination(ctx + 4) = duty;
        type_out = load_duty_destination(ctx + 8);
    } else {
        *duty_out = duty;
    }
    *type_out = src[0];

    return 0;
}
