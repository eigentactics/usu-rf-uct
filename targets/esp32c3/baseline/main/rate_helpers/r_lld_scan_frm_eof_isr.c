/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*u32_fn1)(uint32_t);
typedef uint32_t (*u32_fn3)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*missing_env_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*void_fn1)(uint32_t);
typedef void (*event_fn)(volatile uint8_t *, uint32_t);
typedef uintptr_t (*map_fn)(uint32_t);
typedef const volatile uint8_t *(*config_fn)(void);
typedef void (*diagnostic_fn)(uint32_t, const char *, uint32_t);

static inline uint32_t load_word(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline void **ip_table(void)
{
    return *(void **volatile *)&r_ip_funcs_p;
}

static inline void **plf_table(void)
{
    return *(void **volatile *)&r_plf_funcs_p;
}

static inline void *slot(void **table, unsigned byte_offset)
{
    return ((void *volatile *)table)[byte_offset / 4u];
}

static inline volatile alias_u16 *scan_control(uint32_t offset)
{
    uintptr_t base = ((map_fn)slot(plf_table(), 188))(1024u);
    return (volatile alias_u16 *)(base + offset);
}

static void finish_aux(uint32_t index, uint32_t line)
{
    const volatile uint8_t *config = ((config_fn)slot(plf_table(), 240))();

    if (config[24] == 0)
        ((diagnostic_fn)slot(plf_table(), 8))(0, "lld_scan.c", line);

    ((void_fn1)slot(ip_table(), 1096))(index);
}

static uint32_t scan_eof_impl(uint32_t index, uint32_t arg1, uint32_t incoming_a2)
    __asm__("scan_eof_impl") __attribute__((used, noinline));

static uint32_t scan_eof_impl(uint32_t index, uint32_t arg1, uint32_t incoming_a2)
{
    uint32_t env = load_word((uintptr_t)lld_scan_env);
    volatile uint8_t *event = 0;

    if (env != 0)
        event = (volatile uint8_t *)(uintptr_t)
            load_word((uintptr_t)env + index * 4u);

    if (event == 0)
        return ((missing_env_fn)slot(plf_table(), 12))(index, env, "lld_scan.c", 0x9f7u);

    uint8_t previous_state = event[60];
    event[60] = 0;
    uint32_t label = event[56];
    void **ip = ip_table();

    if (previous_state == 2) {
        for (;;) {
            ip = ip_table();
            uint32_t rx = ((u32_fn1)slot(ip, 676))(label);
            ip = ip_table();
            if (rx == 0)
                return ((u32_fn1)slot(ip, 996))(0);
            ((void_fn1)slot(ip, 680))(rx);
        }
    }

    ((event_fn)slot(ip, 1720))(event, 1);

    uint32_t offset = label * 90u + 24u;
    if ((*scan_control(offset) & 0x0400u) != 0) {
        uint16_t control = *scan_control(offset);
        volatile alias_u16 *destination = scan_control(offset);
        *destination = (uint16_t)(control & 0xfbffu);

        if (event[61] == 3)
            finish_aux(index, 0x9cbu);
        event[62] = 0;
        event[61] = 0;
    }

    ((void_fn1)slot(ip_table(), 1032))(index);

    uint8_t status = event[62];
    uint8_t aux_state = event[61];
    if (status == 2 || (event[67] == 0 && status == 1)) {
        if (aux_state == 3)
            finish_aux(index, 0x9e0u);
        event[62] = 0;
        event[61] = 0;
    } else if (aux_state == 2) {
        event[61] = 0;
    }

    return ((u32_fn3)slot(ip_table(), 1072))(index, arg1, incoming_a2);
}

/* The retail entry forwards a2 even though its public prototype names only
   two arguments. Preserve that register before entering compiler-generated C. */
__attribute__((naked))
uint32_t r_lld_scan_frm_eof_isr(uint32_t index, uint32_t arg1)
{
    __asm__("tail scan_eof_impl");
}
