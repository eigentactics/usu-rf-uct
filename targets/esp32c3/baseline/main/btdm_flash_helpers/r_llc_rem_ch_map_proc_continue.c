/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern unsigned char *llc_env[];

extern unsigned char *r_llc_proc_get(uint32_t link_id, uint32_t proc_id);
extern uint32_t r_llc_proc_state_get(const void *proc);
extern uint32_t r_llc_proc_state_set(void *proc, uint32_t link_id,
                                    uint32_t state);
extern uint32_t r_llc_proc_unreg(uint32_t link_id, uint32_t proc_id);
extern uint32_t r_lld_con_ch_map_update(uint32_t link_id, const void *map,
                                       uint32_t instant);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t arg);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t arg1, uint32_t arg2);
extern uint32_t r_assert_param(uint32_t arg1, uint32_t arg2,
                              const char *file, uint32_t line);

/* Keep the external memcpy call even when compiling with builtins enabled. */
extern void *llc_copy(void *dst, const void *src, size_t len) __asm__("memcpy");

/*
 * The disassembly identifies the assertion operand only by its local label.
 * Expose the original .LC0 at link time, or define LLC_CHMAP_ASSERT_FILE
 * to its exact string literal recovered from llc_chmap_upd.o.
 */
#ifndef LLC_CHMAP_ASSERT_FILE
extern const char llc_chmap_assert_file[] __asm__("w59_llc_chmap_upd_LC0");
#define LLC_CHMAP_ASSERT_FILE llc_chmap_assert_file
#endif

typedef uint16_t llc_halfword __attribute__((__may_alias__));

uint32_t r_llc_rem_ch_map_proc_continue(uint32_t link_id,
                                       uint32_t expected_state,
                                       uint32_t log_arg)
{
    unsigned char *env = llc_env[link_id];
    unsigned char *proc = r_llc_proc_get(link_id, 1);
    volatile llc_halfword *flags = (volatile llc_halfword *)(env + 66);
    uint32_t link_field = link_id << 16;

    r_ble_log_internal_x2(UINT32_C(0x404f0080),
                         (expected_state << 24) | link_field | *flags,
                         log_arg);

    if (r_llc_proc_state_get(proc) != expected_state) {
        uint32_t actual_state = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(UINT32_C(0x804f0081),
                             (expected_state << 16) |
                             (actual_state << 8) | link_id);
    } else {
        switch (r_llc_proc_state_get(proc)) {
        case 3: {
            volatile const llc_halfword *instant_field =
                (volatile const llc_halfword *)(proc + 14);
            uint16_t old_flags = *flags;
            uint16_t instant = *instant_field;

            *flags = (uint16_t)(old_flags | UINT16_C(0x0010));
            if (r_lld_con_ch_map_update(link_id, proc + 8, instant) == 0)
                return r_llc_proc_state_set(proc, link_id, 4);

            r_ble_log_internal_x1(UINT32_C(0x804f0082),
                                 link_field | *instant_field);
            break;
        }
        case 4:
            llc_copy(env + 8, proc + 8, 5);
            break;
        default: {
            uint32_t actual_state = r_llc_proc_state_get(proc);
            return r_assert_param(link_id, actual_state,
                                  LLC_CHMAP_ASSERT_FILE, 297);
        }
        }
    }

    *flags = (uint16_t)(*flags & UINT16_C(0xffef));
    return r_llc_proc_unreg(link_id, 1);
}
