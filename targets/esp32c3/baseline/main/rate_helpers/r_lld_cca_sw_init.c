/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern void bt_bb_tx_cca_set(uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t);

uint32_t r_lld_cca_sw_init(void);

typedef uint32_t cca_word_t __attribute__((__may_alias__));
typedef uint16_t cca_half_t __attribute__((__may_alias__));

typedef uint32_t (*get_word_fn)(void);
typedef const uint8_t *(*get_config_fn)(void);
typedef void (*setup_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*enable_fn)(uint32_t);
typedef uint32_t (*finish_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t cca_sw_init_impl(uint32_t incoming_a0)
    __asm__("cca_sw_init_impl") __attribute__((__used__, __noinline__));

/* The already-initialized path returns with the incoming a0 unchanged. */
__asm__(
    ".pushsection .text.r_lld_cca_sw_init,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl r_lld_cca_sw_init\n"
    ".type r_lld_cca_sw_init, @function\n"
    "r_lld_cca_sw_init:\n"
    "    tail cca_sw_init_impl\n"
    ".size r_lld_cca_sw_init, .-r_lld_cca_sw_init\n"
    ".popsection\n"
);

static uint32_t cca_sw_init_impl(uint32_t incoming_a0)
{
    volatile uint8_t *state =
        (volatile uint8_t *)(uintptr_t)*(volatile uint32_t *)&p_lld_cca;
    uint8_t flags = state[6];

    if (flags & 1u)
        return incoming_a0;

    void **ip = *(void **volatile *)&r_ip_funcs_p;
    state[6] = (uint8_t)(flags | 1u);
    *(volatile cca_word_t *)(state + 0) =
        (uint32_t)(uintptr_t)((void *volatile *)ip)[629];

    uint32_t value = ((get_word_fn)((void *volatile *)ip)[315])();
    volatile uint8_t *current =
        (volatile uint8_t *)(uintptr_t)*(volatile uint32_t *)&p_lld_cca;
    *(volatile cca_word_t *)(state + 28) = value;

    volatile uint8_t *channels =
        (volatile uint8_t *)(uintptr_t)*(volatile cca_word_t *)(current + 40);
    for (unsigned i = 0; i < 40; ++i)
        channels[12u * i] |= 1u;

    *(volatile cca_half_t *)(current + 18) = 1600u;

    ip = *(void **volatile *)&r_ip_funcs_p;
    setup_fn setup = (setup_fn)((void *volatile *)ip)[595];
    void **plf = *(void **volatile *)&r_plf_funcs_p;
    const uint8_t *config =
        ((get_config_fn)((void *volatile *)plf)[60])();
    setup(12u, config[18], 3u, 0u, 0u);

    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x600110d4u;
    *reg &= 0xfe1fffffu;

    ip = *(void **volatile *)&r_ip_funcs_p;
    ((enable_fn)((void *volatile *)ip)[71])(1u);
    bt_bb_tx_cca_set(1u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u);

    plf = *(void **volatile *)&r_plf_funcs_p;
    return ((finish_fn)((void *volatile *)plf)[57])(0u, 0u, 0u);
}
