/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t alias_word_t __attribute__((__may_alias__));

extern volatile alias_word_t llc_env[];

/*
 * The disassembly identifies the assertion string only by its relocation.
 * The link must expose the original llc.o .LC0 as a resolvable symbol.
 */
extern const char llc_assert_file[] __asm__("w59_llc_LC0");

extern void r_assert_param(uint32_t arg0, uint32_t arg1,
                           const char *file, uint32_t line);
extern void r_llc_llcp_trans_timer_set(uint32_t link_id, uint32_t proc_id,
                                      uint32_t enable);
extern uint32_t r_ble_log_internal_x1(uint32_t tag, uint32_t value);

uint32_t r_llc_proc_timer_set(uint32_t link_id, uint32_t proc_id,
                              uint32_t enable)
{
    const uintptr_t slot_addr = (uintptr_t)llc_env + (link_id << 2);
    const volatile alias_word_t *const slot =
        (const volatile alias_word_t *)slot_addr;
    const uint32_t initial_env = *slot;

    if (proc_id > 1u)
        r_assert_param(link_id, proc_id, llc_assert_file, 570u);

    if (initial_env == 0u)
        return link_id;

    /* Reload the slot after the assertion, but test the initial load above. */
    const uintptr_t proc_slot_addr = (uintptr_t)*slot + (proc_id << 2);
    const uint32_t proc_addr =
        *(const volatile alias_word_t *)proc_slot_addr;
    if (proc_addr == 0u)
        return link_id;

    volatile unsigned char *const proc =
        (volatile unsigned char *)(uintptr_t)proc_addr;
    const uint32_t state = proc[6];

    switch (state) {
    case 0:
        if (enable != 0u) {
            proc[6] = 1u;
            r_llc_llcp_trans_timer_set(link_id, proc_id, 1u);
        }
        break;

    case 1:
        if (enable == 0u)
            proc[6] = 0u;
        r_llc_llcp_trans_timer_set(link_id, proc_id, enable != 0u);
        break;

    case 2:
        if (enable == 0u)
            proc[6] = 3u;
        break;

    case 3:
        if (enable != 0u)
            proc[6] = 2u;
        break;

    default:
        r_assert_param(proc[4], state, llc_assert_file, 626u);
        break;
    }

    const uint32_t logged_state = proc[6];
    return r_ble_log_internal_x1(
        0x400f007bu,
        (logged_state << 24) | (enable << 16) | (proc_id << 8) | link_id);
}
