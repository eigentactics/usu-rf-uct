/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint16_t load_halfword(const volatile uint8_t *p)
{
    return *(const volatile alias_u16 *)p;
}

uint32_t hci_host_nb_cmp_pkts_cmd_handler(uint32_t params_addr,
                                        uint32_t opcode)
{
    const volatile uint8_t *params =
        (const volatile uint8_t *)(uintptr_t)params_addr;
    uint16_t completed = 0;

    for (uint32_t i = 0; i < params[0]; ++i) {
        void *volatile *plf = r_plf_funcs_p;
        const volatile uint8_t *(*get_config)(void) =
            (const volatile uint8_t *(*)(void))plf[14];
        const volatile uint8_t *entry = params + 2u * i;
        uint16_t handle = load_halfword(entry + 2);
        const volatile uint8_t *config = get_config();

        if (handle >= config[13]) {
            plf = r_plf_funcs_p;
            ((void (*)(uint32_t, const char *, uint32_t))plf[2])(
                0, "llm_hci.c", 417);

            void *volatile *ip = r_ip_funcs_p;
            ((void (*)(uint32_t, uint32_t))ip[302])(opcode, 18);
            return 0;
        }

        completed = (uint16_t)(completed + load_halfword(entry + 24));
    }

    void *volatile *ip = r_ip_funcs_p;
    uint32_t a0 = ((uint32_t (*)(uint32_t))ip[47])(completed);

    ip = r_ip_funcs_p;
    ((void (*)(uint32_t))ip[13])(a0);
    return 0;
}
