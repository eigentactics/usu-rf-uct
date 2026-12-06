/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*msg_send_fn)(void *);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

uint32_t r_misc_free_em_buf_in_isr(uint32_t kind, uint32_t offset)
{
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *msg = alloc(0x901u, 4u, 255u, 4u);

    if (msg == 0) {
        assert_fn fail = (assert_fn)r_plf_funcs_p[8 / 4];
        /* The disassembly does not include the contents of .LC0. */
        return fail(0u, "misc.c", 163u);
    }

    msg[0] = (uint8_t)kind;
    void **modules = r_modules_funcs_p;
    *(uint16_t *)(msg + 2) = (uint16_t)offset;

    return ((msg_send_fn)modules[224 / 4])(msg);
}
