/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_modules_funcs_p;

static uint32_t timer_load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t timer_load_le32(const uint8_t *p)
{
    return timer_load_le16(p) | (timer_load_le16(p + 2) << 16);
}

uint32_t r_ke_timer_clear(uint32_t timer_id, uint32_t task_id)
{
    uint8_t *queue = ke_env + 16;
    uint8_t *removed = (uint8_t *)(uintptr_t)timer_load_le32(queue);

    if (removed == 0)
        return timer_id;

    void **modules = r_modules_funcs_p;

    if (timer_load_le16(removed + 4) == timer_id &&
        timer_load_le16(removed + 6) == task_id) {
        ((void *(*)(void *))modules[64 / 4])(queue);

        const uint8_t *next =
            (const uint8_t *)(uintptr_t)timer_load_le32(queue);
        uint32_t deadline = next ? timer_load_le32(next + 8) : UINT32_MAX;

        ((void (*)(uint32_t))r_modules_funcs_p[716 / 4])(deadline);

        if (next != 0 &&
            ((uint32_t (*)(uint32_t))r_modules_funcs_p[172 / 4])(
                timer_load_le32(next + 8)) != 0) {
            ((void (*)(uint32_t))r_modules_funcs_p[264 / 4])(4);
        }
    } else {
        uint32_t key = (timer_id << 16) | task_id;
        removed = ((void *(*)(void *, void *, uint32_t))modules[344 / 4])(
            queue, modules[160 / 4], key);

        if (removed == 0)
            return 0;
    }

    return ((uint32_t (*)(void *))r_modules_funcs_p[272 / 4])(removed);
}
