/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_init_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t word_alias_t __attribute__((__may_alias__));
typedef uint16_t halfword_alias_t __attribute__((__may_alias__));

typedef uint32_t (*hook_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*one_arg_fn)(uint32_t);
typedef uint32_t (*word_fn)(uint32_t);
typedef void (*two_arg_fn)(uint32_t, uint32_t);
typedef void (*three_arg_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

static inline uint32_t load_word(uint32_t address)
{
    return *(const volatile word_alias_t *)(uintptr_t)address;
}

static inline uint32_t init_env_base(void)
{
    return load_word((uint32_t)(uintptr_t)lld_init_env);
}

#define IP_SLOT(type, offset) \
    ((type)r_ip_funcs_p[(offset) / 4u])
#define PLF_SLOT(type, offset) \
    ((type)r_plf_funcs_p[(offset) / 4u])

static inline volatile halfword_alias_t *control_word(uint32_t offset)
{
    uint32_t base = PLF_SLOT(word_fn, 188)(1024u);
    return (volatile halfword_alias_t *)(uintptr_t)(base + offset);
}

uint32_t r_lld_init_frm_eof_isr(uint32_t index, uint32_t arg1, uint32_t arg2)
{
    uint32_t result = IP_SLOT(hook_fn, 2096)(1u, index, arg1, arg2);
    if (result != 0u)
        return result;

    IP_SLOT(one_arg_fn, 1968)(arg2);

    uint32_t base = init_env_base();
    uint32_t slot_offset = index << 2;
    uint32_t event_address = base != 0u ? load_word(base + slot_offset) : 0u;

    if (event_address == 0u) {
        PLF_SLOT(report_fn, 12)(index, base, "lld_init.c", 1268u);
    } else {
        volatile uint8_t *event = (volatile uint8_t *)(uintptr_t)event_address;
        uint8_t state = event[49];
        event[49] = 0u;
        uint32_t activity = event[82];

        if (state == 2u) {
            for (;;) {
                uint32_t packet = IP_SLOT(word_fn, 676)(activity);
                if (packet == 0u) {
                    IP_SLOT(one_arg_fn, 1108)(packet);
                    break;
                }
                IP_SLOT(one_arg_fn, 680)(packet);
            }
        } else {
            IP_SLOT(two_arg_fn, 1720)(event_address, 1u);

            uint32_t offset = activity * 90u + 24u;
            if ((*control_word(offset) & 0x0400u) != 0u) {
                uint16_t value = *control_word(offset);
                *control_word(offset) = (uint16_t)(value & 0xfbffu);
                event[61] = 0u;
            }

            IP_SLOT(one_arg_fn, 1140)(index);
            IP_SLOT(one_arg_fn, 1156)(index);

            base = init_env_base();
            if (base != 0u && load_word(base + slot_offset) != 0u)
                IP_SLOT(three_arg_fn, 1164)(index, arg1, arg2);
        }
    }

    return IP_SLOT(hook_fn, 2096)(0u, index, arg1, arg2);
}
