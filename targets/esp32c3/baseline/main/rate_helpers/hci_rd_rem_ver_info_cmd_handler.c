/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

uint32_t hci_rd_rem_ver_info_cmd_handler(void *arg0, uint32_t arg1,
                                        uint32_t opcode)
{
    typedef const uint8_t *(*config_fn)(void *, uint32_t, uint32_t);
    typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*init_fn)(uint8_t *, uint32_t, uint32_t);
    typedef void (*send_fn)(uint8_t *);
    typedef void (*status_fn)(uint32_t, uint32_t, uint32_t);

    uint32_t link_id = (uint32_t)(uintptr_t)arg0;
    const uint8_t *slot = llc_env + (link_id << 2);
    uint8_t *saved_env;
    uint32_t status = 12;

    memcpy(&saved_env, slot, sizeof saved_env);

    /* The original indirect call leaves a0-a2 as received. */
    const uint8_t *config =
        ((config_fn)r_plf_funcs_p[56 / 4])(arg0, arg1, opcode);

    if (link_id < config[13]) {
        uint8_t *current_env;

        memcpy(&current_env, slot, sizeof current_env);
        if (current_env != NULL && (current_env[68] & 3u) != 3u) {
            if ((saved_env[69] & 2u) != 0u) {
                status = 58;
            } else {
                uint32_t task_id = (link_id << 8) | 1u;
                uint8_t *msg = ((alloc_fn)r_modules_funcs_p[200 / 4])(
                    262, task_id, task_id, 12);

                msg[4] = 2;
                ((init_fn)r_ip_funcs_p[1668 / 4])(msg, link_id, 0);

                void *callback = r_ip_funcs_p[1580 / 4];
                memcpy(msg, &callback, sizeof callback);
                msg[8] = 1;
                ((send_fn)r_modules_funcs_p[224 / 4])(msg);

                saved_env[69] |= 2u;
                status = 0;
            }
        }
    }

    ((status_fn)r_ip_funcs_p[1588 / 4])(link_id, opcode, status);
    return 0;
}
