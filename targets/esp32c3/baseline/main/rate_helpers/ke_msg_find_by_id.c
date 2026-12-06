/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t ke_msg_find_by_id(void *id, void *queue)
{
    const uint32_t wanted = (uint32_t)(uintptr_t)id;
    uint32_t current = load_le32(queue);

    while (current != 0) {
        const unsigned char *msg = (const unsigned char *)(uintptr_t)current;
        const uint32_t msg_id = (uint32_t)msg[4] | ((uint32_t)msg[5] << 8);

        if (msg_id == wanted)
            return current;

        current = load_le32(msg);
    }

    return 0;
}
