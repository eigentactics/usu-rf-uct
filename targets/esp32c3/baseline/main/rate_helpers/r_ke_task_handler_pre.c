/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t lld_init_end_ind_pre_handler(uint16_t, void *,
                                             uint16_t, uint16_t);

static uint16_t load_le16(const unsigned char *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

uint32_t r_ke_task_handler_pre(void *arg)
{
    unsigned char *msg = arg;
    uint16_t id = load_le16(msg + 4);

    if (id != 521)
        return (uint32_t)(uintptr_t)arg;

    uint16_t src = load_le16(msg + 8);
    uint16_t dest = load_le16(msg + 6);

    return lld_init_end_ind_pre_handler(id, msg + 12, dest, src);
}
