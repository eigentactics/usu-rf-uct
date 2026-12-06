/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ann_interval[8];

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

uint32_t esp_mesh_get_announce_interval(void *first, void *second,
                                        uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (first != 0)
        *(mesh_word_t *)first =
            *(const mesh_word_t *)(g_mesh_ann_interval + 0);

    if (second != 0)
        *(mesh_word_t *)second =
            *(const mesh_word_t *)(g_mesh_ann_interval + 4);

    return 0;
}
