/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef void (*h4tl_read_cb_t)(void *, uint8_t);
typedef void (*h4tl_read_t)(uint8_t *, uint32_t, h4tl_read_cb_t, void *);
typedef uint32_t (*h4tl_event_fn_t)(uint32_t);

static uint32_t __attribute__((used, noinline))
h4tl_read_hdr_impl(void *ctx, uint32_t incoming_a1)
{
    uint8_t *env = ctx;
    const void *eif;
    h4tl_read_t read;

    env[20] = 1;
    void **modules = r_modules_funcs_p;
    memcpy(&eif, env, sizeof eif);
    h4tl_read_cb_t done = (h4tl_read_cb_t)modules[132 / 4];
    memcpy(&read, eif, sizeof read);

    read(env + 10, incoming_a1, done, ctx);

    modules = r_modules_funcs_p;
    return ((h4tl_event_fn_t)modules[692 / 4])(4);
}

uint32_t r_h4tl_read_hdr(void *);

/* The original forwards the incoming a1 even though the public prototype
 * names only a0. Preserve both registers at the C implementation's entry. */
__asm__(
    ".pushsection .text.r_h4tl_read_hdr,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_h4tl_read_hdr\n"
    ".type r_h4tl_read_hdr, @function\n"
    "r_h4tl_read_hdr:\n"
    "    tail h4tl_read_hdr_impl\n"
    ".size r_h4tl_read_hdr, .-r_h4tl_read_hdr\n"
    ".popsection\n"
);
