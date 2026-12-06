/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t llc_env[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

/* Keep this call external even when the compiler recognizes memcpy. */
extern void *chmap_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int32_t alias_i32 __attribute__((__may_alias__));

typedef uint32_t (*proc_query_fn)(uint32_t, uint32_t);
typedef uint32_t (*channel_count_fn)(const uint8_t *);
typedef const uint8_t *(*config_get_fn)(void);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*proc_init_fn)(uint8_t *, uint32_t, uint32_t);
typedef void (*proc_register_fn)(uint32_t, uint32_t, uint8_t *);
typedef void (*state_set_fn)(uint32_t, uint32_t, uint32_t);

static inline void *table_slot(void **table, unsigned byte_offset)
{
    return *(void *volatile *)&table[byte_offset / 4u];
}

uint32_t ll_channel_map_ind_handler_hack(uint32_t, uint32_t);

/* The binary consumes the incoming a2 even though the public prototype
   names only a0 and a1. Forward all three registers without a C prologue. */
__asm__(
    ".pushsection .text.ll_channel_map_ind_handler_hack,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl ll_channel_map_ind_handler_hack\n"
    ".type ll_channel_map_ind_handler_hack,@function\n"
    "ll_channel_map_ind_handler_hack:\n"
    "tail ll_channel_map_ind_handler_hack_body\n"
    ".size ll_channel_map_ind_handler_hack, .-ll_channel_map_ind_handler_hack\n"
    ".popsection\n"
);

static uint32_t __attribute__((__used__, __noinline__))
chmap_body(uint32_t link_id, uint32_t indication, uint32_t event_counter)
    __asm__("ll_channel_map_ind_handler_hack_body");

static uint32_t
chmap_body(uint32_t link_id, uint32_t indication, uint32_t event_counter)
{
    uintptr_t env_slot = (uintptr_t)llc_env + (link_id << 2);
    uintptr_t env = *(const volatile alias_u32 *)env_slot;

    if ((*(const volatile alias_u16 *)(env + 66u) & 1u) != 0u)
        return 36u;

    if (((proc_query_fn)table_slot(r_ip_funcs_p, 1656u))(link_id, 1u) != 0u)
        return 36u;

    const uint8_t *ind = (const uint8_t *)(uintptr_t)indication;
    const uint8_t *map = ind + 1;

    if (((channel_count_fn)table_slot(r_modules_funcs_p, 12u))(map) <= 1u)
        return 32u;

    if ((((const volatile uint8_t *)ind)[5] & 0xe0u) != 0u)
        return 32u;

    const volatile alias_u16 *instant =
        (const volatile alias_u16 *)(ind + 6);

    if ((uint16_t)(event_counter - *instant) <= 0x7ffeu) {
        const volatile uint8_t *config =
            ((config_get_fn)table_slot(r_plf_funcs_p, 240u))();

        if ((config[29] & 2u) != 0u)
            return 40u;

        if (*(const volatile alias_i32 *)g_bt_plf_log_level > 2)
            ets_printf("chm_upd: %u %u %u\n", link_id, event_counter, (unsigned)*instant);
    }

    uint32_t task = (link_id << 8) | 1u;
    uint8_t *proc = ((alloc_fn)table_slot(r_modules_funcs_p, 200u))(
        269u, task, task, 16u);

    ((volatile uint8_t *)proc)[4] = 6u;
    ((proc_init_fn)table_slot(r_ip_funcs_p, 1668u))(proc, link_id, 3u);

    void **ip = r_ip_funcs_p;
    *(volatile alias_u32 *)proc = (uint32_t)(uintptr_t)table_slot(ip, 1560u);
    chmap_memcpy(proc + 8, map, 5u);
    *(volatile alias_u16 *)(proc + 14) = *instant;

    ((proc_register_fn)table_slot(ip, 1660u))(link_id, 1u, proc);
    ((state_set_fn)table_slot(r_ip_funcs_p, 1568u))(link_id, 3u, 0u);
    return 0u;
}
