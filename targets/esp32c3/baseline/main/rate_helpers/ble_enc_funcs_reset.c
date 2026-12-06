/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t r_lld_res_list_clear_hack[];
extern uint8_t r_lld_res_list_priv_mode_update_hack[];
extern uint8_t r_lld_res_list_rem_hack[];
extern uint8_t r_llc_le_ping_restart_hack[];
extern uint8_t r_llc_rem_encrypt_proc_continue_eco[];
extern uint8_t r_llc_llcp_tx_check_hack[];
extern uint8_t r_lld_res_list_peer_update_hack[];

uint32_t ble_enc_funcs_reset(void)
{
    /* The original leaves the incoming value in a0 unchanged. */
    register uint32_t result __asm__("a0");

    __asm__ volatile (
        "lui a5, %%hi(r_ip_funcs_p)\n\t"
        "lw a5, %%lo(r_ip_funcs_p)(a5)\n\t"

        "la a4, r_lld_res_list_clear_hack\n\t"
        "sw a4, 632(a5)\n\t"
        "la a4, r_lld_res_list_priv_mode_update_hack\n\t"
        "sw a4, 652(a5)\n\t"
        "la a4, r_lld_res_list_rem_hack\n\t"
        "sw a4, 656(a5)\n\t"
        "la a4, r_llc_le_ping_restart_hack\n\t"
        "sw a4, 1552(a5)\n\t"
        "la a4, r_llc_rem_encrypt_proc_continue_eco\n\t"
        "sw a4, 1436(a5)\n\t"
        "addi a3, a5, 1408\n\t"
        "sw a4, 752(a3)\n\t"
        "la a4, r_llc_llcp_tx_check_hack\n\t"
        "sw a4, 56(a3)\n\t"
        "la a4, r_lld_res_list_peer_update_hack\n\t"
        "sw a4, 648(a5)"
        : "=r" (result)
        :
        : "a3", "a4", "a5", "memory"
    );

    return result;
}
