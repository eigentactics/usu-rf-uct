/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t h4tl_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t h4tl_u16 __attribute__((__may_alias__));
typedef uint32_t h4tl_u32 __attribute__((__may_alias__));

typedef void (*h4tl_enter_fn)(uint32_t);
typedef uint32_t (*h4tl_diag_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*h4tl_done_fn)(void *, uint8_t);
typedef uint32_t (*h4tl_send_fn)(uint8_t *, uint32_t, h4tl_done_fn, void *);

uint32_t r_h4tl_write(uint32_t type, void *payload, void *length_arg,
                     uint32_t context)
{
    static const char source_file[] = "h4tl.c";
    const uint32_t length = (uint32_t)(uintptr_t)length_arg;

    ((h4tl_enter_fn)r_modules_funcs_p[173])(2);

    uint8_t *packet = (uint8_t *)payload - 1;
    *(volatile uint8_t *)packet = (uint8_t)type;

    if ((uint8_t)(type - 1u) > 4u) {
        ((h4tl_diag_fn)r_plf_funcs_p[3])(type, 1, source_file, 1269);
        return ((h4tl_diag_fn)r_plf_funcs_p[3])(type, 1, source_file, 1293);
    }

    const uint8_t state = *(volatile uint8_t *)(h4tl_env + 36);
    *(volatile h4tl_u32 *)(h4tl_env + 24) = (uint32_t)(uintptr_t)packet;
    *(volatile h4tl_u16 *)(h4tl_env + 32) = (uint16_t)length;
    *(volatile h4tl_u32 *)(h4tl_env + 28) = context;

    if (state != UINT8_MAX)
        return (uint32_t)(uintptr_t)packet;

    void **modules = r_modules_funcs_p;
    *(volatile uint8_t *)(h4tl_env + 36) = 0;

    const uintptr_t interface = *(volatile h4tl_u32 *)h4tl_env;
    h4tl_done_fn done = (h4tl_done_fn)modules[37];
    h4tl_send_fn send =
        (h4tl_send_fn)(uintptr_t)*(volatile h4tl_u32 *)(interface + 4u);

    return send(packet, length + 1u, done, h4tl_env);
}
