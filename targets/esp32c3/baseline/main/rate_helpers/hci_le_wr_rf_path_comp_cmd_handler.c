/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void *p_llm_env;

uint32_t hci_le_wr_rf_path_comp_cmd_handler(uint32_t arg)
{
    typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef const uint8_t *(*config_fn)(uint8_t *);
    typedef void (*send_fn)(uint8_t *);

    uint8_t *reply =
        ((alloc_fn)r_modules_funcs_p[50])(0x1101u, 0u, 0x204du, 1u);
    /* The RV32 call leaves the allocation result in a0 for this slot. */
    const uint8_t *config = ((config_fn)r_plf_funcs_p[60])(reply);
    uint8_t status = 0x0cu;

    if (config[24] != 0u) {
        const uint16_t *params = (const uint16_t *)(uintptr_t)arg;
        uint16_t rx = params[1];

        status = 0x12u;
        if ((uint16_t)(rx + 1280u) <= 2560u) {
            uint16_t tx = params[0];

            if ((uint16_t)(tx + 1280u) <= 2560u) {
                uint8_t *env = (uint8_t *)p_llm_env;

                *(uint16_t *)(env + 200) = rx;
                *(uint16_t *)(env + 202) = tx;
                status = 0u;
            }
        }
    }

    reply[0] = status;
    ((send_fn)r_ip_funcs_p[35])(reply);
    return 0u;
}
