/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_llc_ch_map_up_proc_err_cb(uint32_t, uint32_t);

typedef uint32_t (*ip_callback_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*plf_callback_t)(uint32_t, uint32_t, const char *, uint32_t);

/*
 * The zero-event path consumes the incoming a2 as a byte pointer, even
 * though the public prototype names only a0 and a1. The entry shim
 * forwards all three registers unchanged to the C implementation.
 */
static uint32_t __attribute__((used, noinline))
ch_map_up_proc_err_impl(uint32_t link_id, uint32_t event,
                       const uint8_t *event_data)
    __asm__("ch_map_up_proc_err_impl");

static uint32_t
ch_map_up_proc_err_impl(uint32_t link_id, uint32_t event,
                       const uint8_t *event_data)
{
    if (event != 0) {
        if ((uint8_t)(event - 1u) <= 2u)
            return link_id;

        return ((plf_callback_t)r_plf_funcs_p[12 / 4])(
            link_id, event, "llc_chmap_upd.c", 370u);
    }

    const uint32_t detail = *event_data;
    uint32_t result = ((ip_callback_t)r_ip_funcs_p[1656 / 4])(
        link_id, 0u, detail);

    if (result == 6u)
        return ((ip_callback_t)r_ip_funcs_p[1564 / 4])(
            link_id, 2u, detail);

    result = ((ip_callback_t)r_ip_funcs_p[1656 / 4])(
        link_id, 1u, detail);

    if (result == 6u)
        return ((ip_callback_t)r_ip_funcs_p[1568 / 4])(
            link_id, 5u, detail);

    return result;
}

__asm__(
    ".pushsection .text.r_llc_ch_map_up_proc_err_cb,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_llc_ch_map_up_proc_err_cb\n"
    ".type r_llc_ch_map_up_proc_err_cb,@function\n"
    "r_llc_ch_map_up_proc_err_cb:\n"
    "    tail ch_map_up_proc_err_impl\n"
    ".size r_llc_ch_map_up_proc_err_cb, .-r_llc_ch_map_up_proc_err_cb\n"
    ".popsection\n"
);
