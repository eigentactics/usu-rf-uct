/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t *p_llm_env;

extern uint32_t r_llm_adv_hdl_to_id(uint8_t handle, uint32_t arg);
extern const uint8_t *r_sdk_config_get_opts(void);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);
extern void r_lld_adv_rand_addr_update(uint32_t id, uint32_t addr_lo,
                                       uint16_t addr_hi);

/* Keep the external memcpy call even when compiling with builtins enabled. */
extern void *copy_adv_addr(void *dst, const void *src, size_t size)
    __asm__("memcpy");

typedef uint8_t *env_ptr_word __attribute__((__may_alias__));
typedef uint16_t flags_word __attribute__((__may_alias__));

int f_hci_le_set_adv_set_rand_addr_cmd_handler(const uint8_t *params,
                                              uint16_t opcode)
{
    uint8_t *env = *(env_ptr_word volatile *)&p_llm_env;
    uint8_t status;

    if (env[215] == 1) {
        status = 0x0c;
    } else {
        env[215] = 2;

        uint32_t id = r_llm_adv_hdl_to_id(params[0], 0);
        const uint8_t *opts = r_sdk_config_get_opts();

        if (id >= opts[13]) {
            status = 0x42;
        } else {
            env = *(env_ptr_word volatile *)&p_llm_env;
            uint8_t *sets = *(env_ptr_word volatile *)(env + 8);
            uint8_t *set = sets + 68u * id;
            uint8_t state = set[64];
            const uint8_t *config = *(env_ptr_word volatile *)set;

            if (state == 2 && (*(const flags_word *)(config + 2) & 1u)) {
                status = 0x0c;
            } else {
                copy_adv_addr(set + 4, params + 1, 6);
                status = 0;

                if (state == 2) {
                    uint32_t addr_lo = (uint32_t)params[1]
                                     | ((uint32_t)params[2] << 8)
                                     | ((uint32_t)params[3] << 16)
                                     | ((uint32_t)params[4] << 24);
                    uint16_t addr_hi = (uint16_t)((uint32_t)params[5]
                                                | ((uint32_t)params[6] << 8));

                    r_lld_adv_rand_addr_update(id, addr_lo, addr_hi);
                }
            }
        }
    }

    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
