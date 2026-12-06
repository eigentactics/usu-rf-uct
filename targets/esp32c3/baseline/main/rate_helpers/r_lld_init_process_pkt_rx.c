/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_init_env[];
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t half_alias __attribute__((__may_alias__));

typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*rx_pending_fn)(uint32_t);
typedef void (*rx_release_fn)(void);
typedef uintptr_t (*exchange_base_fn)(uint32_t);
typedef uintptr_t (*config_fn)(void);
typedef void (*rx_handler_fn)(uint32_t, uint32_t);

static inline void **ip_table(void)
{
    return *(void **volatile *)&r_ip_funcs_p;
}

static inline void **plf_table(void)
{
    return *(void **volatile *)&r_plf_funcs_p;
}

static inline uint8_t load8(uintptr_t address)
{
    return *(const volatile uint8_t *)address;
}

static inline uint16_t load16(uintptr_t address)
{
    return *(const volatile half_alias *)address;
}

static inline uint32_t load32(uintptr_t address)
{
    return *(const volatile word_alias *)address;
}

static inline uintptr_t exchange_base(void)
{
    return ((exchange_base_fn)plf_table()[188 / 4])(0x1000u);
}

uint32_t r_lld_init_process_pkt_rx(uint32_t index)
{
    const uintptr_t env = load32((uintptr_t)lld_init_env);
    const uintptr_t context = env ? load32(env + (index << 2)) : 0;

    if (context == 0)
        return ((assert_fn)plf_table()[8 / 4])(0, "lld_init.c", 972);

    while (((rx_pending_fn)ip_table()[676 / 4])(load8(context + 82)) != 0) {
        const uintptr_t lld = (uintptr_t)*(void *volatile *)&p_lld_env;
        const uintptr_t descriptor = 20u * load8(lld + 216);
        const uint16_t status = load16(exchange_base() + descriptor + 2);

        if ((status & 0x603du) == 0 && load8(env + 80) == 0) {
            const uint8_t header =
                (uint8_t)load16(exchange_base() + descriptor + 4);
            const uint32_t data =
                load16(exchange_base() + descriptor + 18);

            *(volatile uint8_t *)(context + 80) = 1;

            if ((header & 14u) == 0) {
                ((rx_handler_fn)ip_table()[1144 / 4])(index, data);
            } else {
                const uintptr_t config = ((config_fn)plf_table()[240 / 4])();

                if (load8(config + 24) != 0) {
                    const uint32_t type = header & 15u;
                    const uint16_t flags =
                        load16(exchange_base() + descriptor + 16);
                    void **const table = ip_table();

                    if (type == 7u) {
                        if ((flags & 64u) != 0)
                            ((rx_handler_fn)table[1148 / 4])(index, data);
                    } else if (type == 8u) {
                        ((rx_handler_fn)table[1152 / 4])(index, data);
                    }
                }
            }
        }

        ((rx_release_fn)ip_table()[680 / 4])();
    }

    const uint8_t state = load8(context + 61);
    if (state == 2u || (load8(context + 80) == 0 && state == 1u))
        *(volatile uint8_t *)(context + 61) = 0;

    return 0;
}
