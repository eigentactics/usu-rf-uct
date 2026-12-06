/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

extern void llc_llcp_ch_map_update_ind_pdu_send(uint32_t link_id,
                                               uint16_t instant,
                                               const uint8_t *map);

/* Keep these as external calls even when optimizing a fixed-size copy. */
extern void *chmap_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int chmap_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint8_t *(*proc_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*proc_state_fn)(uint8_t *);
typedef const uint8_t *(*map_get_fn)(uint32_t);
typedef uint32_t (*map_count_fn)(const uint8_t *);
typedef uint32_t (*event_count_fn)(uint32_t);
typedef uint32_t (*map_apply_fn)(uint32_t, uint8_t *, uint32_t);
typedef uint32_t (*proc_set_state_fn)(uint8_t *, uint32_t, uint32_t);
typedef uint32_t (*proc_unregister_fn)(uint32_t, uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))
#define FIELD16(base, offset) \
    (*(volatile alias_u16 *)((base) + (offset)))

uint32_t r_llc_loc_ch_map_proc_continue_hack(uint32_t link_id,
                                            uint32_t expected_state)
{
    uint8_t *env = (uint8_t *)(uintptr_t)
        *(const alias_u32 *)(llc_env + (link_id << 2));
    uint8_t *proc = SLOT(r_ip_funcs_p, 1652, proc_get_fn)(link_id, 0);

    if (SLOT(r_ip_funcs_p, 1664, proc_state_fn)(proc) != expected_state)
        goto finish;

    switch (SLOT(r_ip_funcs_p, 1664, proc_state_fn)(proc)) {
    case 0: {
        _Alignas(8) uint8_t map[5];
        const uint8_t *source = SLOT(r_ip_funcs_p, 1260, map_get_fn)(0);
        chmap_memcpy(map, source, sizeof map);

        uint32_t count = SLOT(r_modules_funcs_p, 12, map_count_fn)(map);
        uint32_t minimum = env[31];
        if (count < minimum) {
            for (unsigned channel = 0; channel < 37; ++channel) {
                unsigned byte = channel >> 3;
                uint8_t bit = (uint8_t)(1u << (channel & 7u));

                if ((map[byte] & bit) == 0) {
                    map[byte] |= bit;
                    count = (uint8_t)(count + 1u);
                    if (count >= minimum)
                        break;
                }
            }
        }

        int difference = chmap_memcmp(env + 8, map, sizeof map);
        uint16_t flags = FIELD16(env, 66);
        void **ip = r_ip_funcs_p;
        if (difference == 0)
            goto finish;

        FIELD16(env, 66) = (uint16_t)(flags | 0x0010u);
        uint32_t event_count = SLOT(ip, 824, event_count_fn)(link_id);
        uint16_t instant = (uint16_t)(event_count + FIELD16(env, 16) + 9u);
        FIELD16(proc, 14) = instant;

        uint8_t *proc_map = proc + 8;
        chmap_memcpy(proc_map, map, sizeof map);

        if (SLOT(r_ip_funcs_p, 796, map_apply_fn)(link_id, proc_map, instant))
            goto finish;

        llc_llcp_ch_map_update_ind_pdu_send(link_id, FIELD16(proc, 14),
                                           proc_map);
        return SLOT(r_ip_funcs_p, 1668, proc_set_state_fn)(proc, link_id, 1);
    }

    case 1:
        chmap_memcpy(env + 8, proc + 8, 5);
        goto finish;

    default: {
        assert_fn report = SLOT(r_plf_funcs_p, 12, assert_fn);
        uint32_t state = SLOT(r_ip_funcs_p, 1664, proc_state_fn)(proc);
        return report(link_id, state, "llc_chmap_upd.c", 210);
    }
    }

finish: {
        FIELD16(env, 66) = (uint16_t)(FIELD16(env, 66) & 0xffefu);
        uint32_t result =
            SLOT(r_ip_funcs_p, 1680, proc_unregister_fn)(link_id, 0);
        FIELD16(env, 66) = (uint16_t)(FIELD16(env, 66) & 0xfeffu);
        return result;
    }
}
