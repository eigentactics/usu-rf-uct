/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint8_t *(*get_proc_fn)(uint32_t, uint32_t);
typedef uint32_t (*get_state_fn)(uint8_t *);
typedef uint32_t (*apply_map_fn)(uint32_t, uint8_t *, uint32_t);
typedef uint32_t (*set_state_fn)(uint8_t *, uint32_t, uint32_t);
typedef uint32_t (*finish_proc_fn)(uint32_t, uint32_t);
typedef uint32_t (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_llc_rem_ch_map_proc_continue(uint32_t link_id,
                                       uint32_t expected_state)
{
    uint32_t env_addr =
        *(volatile alias_u32 *)(llc_env + (link_id << 2));
    uint8_t *env = (uint8_t *)(uintptr_t)env_addr;
    uint8_t *proc = ((get_proc_fn)r_ip_funcs_p[1652 / 4])(link_id, 1);
    volatile alias_u16 *flags = (volatile alias_u16 *)(env + 66);

    if (((get_state_fn)r_ip_funcs_p[1664 / 4])(proc) == expected_state) {
        switch (((get_state_fn)r_ip_funcs_p[1664 / 4])(proc)) {
        case 3: {
            uint16_t old_flags = *flags;
            uint16_t instant = *(volatile alias_u16 *)(proc + 14);
            *flags = (uint16_t)(old_flags | 0x10u);

            if (((apply_map_fn)r_ip_funcs_p[796 / 4])(
                    link_id, proc + 8, instant) == 0) {
                return ((set_state_fn)r_ip_funcs_p[1668 / 4])(
                    proc, link_id, 4);
            }
            break;
        }

        case 4: {
            void *(*volatile copy_map)(void *, const void *, size_t) = memcpy;
            copy_map(env + 8, proc + 8, 5);
            break;
        }

        default: {
            report_fn report = (report_fn)r_plf_funcs_p[12 / 4];
            uint32_t state = ((get_state_fn)r_ip_funcs_p[1664 / 4])(proc);
            return report(link_id, state, "llc_chmap_upd.c", 297);
        }
        }
    }

    *flags = (uint16_t)(*flags & 0xffefu);
    return ((finish_proc_fn)r_ip_funcs_p[1680 / 4])(link_id, 1);
}
