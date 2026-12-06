/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t s_mesh_parent_candidate[184];

uint32_t mesh_get_parent_candidate(void *out, void *unused,
                                   uint32_t unused2, uint32_t unused3)
{
    (void)unused;
    (void)unused2;
    (void)unused3;

    if (out == NULL)
        return 258u;

    /* Use a volatile function pointer to preserve the external memcpy call. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(out, s_mesh_parent_candidate + 4, 92);
    return 0u;
}
