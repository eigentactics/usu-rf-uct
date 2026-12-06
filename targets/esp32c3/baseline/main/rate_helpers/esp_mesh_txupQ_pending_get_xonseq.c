/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t mesh_conn_leave[712];

/* Preserve the external call rather than allowing builtin expansion. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

uint32_t esp_mesh_txupQ_pending_get_xonseq(uint32_t index, uint32_t dst)
{
    if (index == UINT32_MAX || (int32_t)index > 9 || dst == 0)
        return UINT32_MAX;

    uintptr_t entry = (uintptr_t)mesh_conn_leave + (index << 6);

    if (*(const uint8_t *)(entry + 16u) != 0)
        mesh_copy((void *)(uintptr_t)dst, (const void *)(entry + 8u), 12u);

    return 0;
}
