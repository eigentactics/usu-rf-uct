/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint8_t mesh_ps_keep_cnx[48];
extern void pm_stop(uint32_t);

uint32_t esp_mesh_pm_tx_null_process(uint32_t, uint32_t);

typedef uint32_t mesh_alias_u32 __attribute__((__may_alias__));

/* The callback returns its two result words in a0 and a1. */
extern uint64_t mesh_tx_null_call_osi(uint32_t, uint32_t, uint32_t, void *);

static uint32_t __attribute__((__used__, __noinline__))
mesh_tx_null_impl(uint32_t arg0, uint32_t arg1, uint32_t incoming_a2)
{
    volatile mesh_alias_u32 *const state =
        (volatile mesh_alias_u32 *)(void *)mesh_ps_keep_cnx;

    if (arg1 == 1u) {
        void *target = ((void *volatile *)g_osi_funcs_p)[66];

        state[6] = 0;
        uint64_t result = mesh_tx_null_call_osi(arg0, arg1, incoming_a2, target);
        state[4] = (uint32_t)result;
        state[5] = (uint32_t)(result >> 32);
    } else if ((int32_t)incoming_a2 > 15) {
        uint32_t count = state[6] + 1u;

        if ((int32_t)count > 23) {
            state[6] = 0;
            pm_stop(0);
        } else {
            state[6] = count;
        }
    }

    return 0;
}

/*
 * The machine-code entry reads a2 despite the two-argument declaration.
 * Forward it unchanged to the C implementation. The callback trampoline
 * likewise preserves a0-a2 without assuming a C prototype for the OSI slot.
 */
__asm__(
    ".pushsection .text.esp_mesh_pm_tx_null_process,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl esp_mesh_pm_tx_null_process\n"
    ".type esp_mesh_pm_tx_null_process, @function\n"
    "esp_mesh_pm_tx_null_process:\n"
    "    tail mesh_tx_null_impl\n"
    ".size esp_mesh_pm_tx_null_process, .-esp_mesh_pm_tx_null_process\n"
    ".popsection\n"
    ".pushsection .text.mesh_tx_null_call_osi,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".type mesh_tx_null_call_osi, @function\n"
    "mesh_tx_null_call_osi:\n"
    "    jr a3\n"
    ".size mesh_tx_null_call_osi, .-mesh_tx_null_call_osi\n"
    ".popsection\n"
);
