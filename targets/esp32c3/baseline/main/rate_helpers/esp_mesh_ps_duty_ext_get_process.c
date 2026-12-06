/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* The original copies 27 bytes starting at this symbol. */
extern uint8_t esp_mesh_ps_duty[];

/* Preserve the external call rather than allowing builtin expansion. */
extern void *mesh_duty_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t esp_mesh_ps_duty_ext_get_process(void *out, void *arg1,
                                         void *arg2, void *arg3)
{
    (void)arg1;
    (void)arg2;
    (void)arg3;

    mesh_duty_memcpy(out, esp_mesh_ps_duty, 27);
    return 0;
}
