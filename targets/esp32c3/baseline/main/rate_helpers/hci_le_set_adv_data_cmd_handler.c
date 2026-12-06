/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

/* The dispatch-table offsets are byte offsets on RV32 ILP32. */
#define SLOT(table, offset) ((table)[(offset) / 4u])

typedef uint8_t *adv_array_ptr_t __attribute__((__may_alias__));

static uint8_t *adv_record(uint8_t id)
{
    uint8_t *env = p_llm_env;
    uint8_t *records = *(adv_array_ptr_t *)(void *)(env + 8);
    return records + (size_t)id * 68u;
}

uint32_t hci_le_set_adv_data_cmd_handler(void *param, uint32_t opcode)
{
    uint8_t *cmd = param;
    uint8_t *env = p_llm_env;
    uint8_t mode = env[215];
    void **ip = r_ip_funcs_p;
    uint32_t status = 12;

    if (mode != 2) {
        env[215] = 1;
        status = 18;

        if (cmd[0] <= 31) {
            uint32_t lookup = ((uint32_t (*)(uint32_t, uint32_t))
                               SLOT(ip, 1348))(255, 0);
            uint8_t id = (uint8_t)lookup;

            if (lookup == 255) {
                status = ((uint32_t (*)(uint8_t *))
                          SLOT(r_ip_funcs_p, 1196))(&id);
                if (status != 0)
                    goto complete;

                ((void (*)(uint32_t))SLOT(r_ip_funcs_p, 1356))(id);
            }

            uint8_t *record = adv_record(id);
            uint32_t length = cmd[0];
            uint16_t old_buffer = *(uint16_t *)(void *)(record + 40);
            uint32_t new_buffer = 0;

            if (length != 0) {
                new_buffer = ((uint32_t (*)(uint32_t))
                              SLOT(r_ip_funcs_p, 212))(length);
                if (new_buffer == 0) {
                    status = 7;
                    goto complete;
                }

                void **plf = r_plf_funcs_p;
                size_t copy_length = cmd[0];
                void *dst = ((void *(*)(uint32_t))
                             SLOT(plf, 188))(new_buffer);
                memcpy(dst, cmd + 1, copy_length);
            }

            record = adv_record(id);
            *(uint16_t *)(void *)(record + 40) = (uint16_t)new_buffer;
            length = cmd[0];
            uint8_t state = record[64];
            ip = r_ip_funcs_p;
            *(uint16_t *)(void *)(record + 42) = (uint16_t)length;

            if (state == 2) {
                ((void (*)(uint32_t, uint32_t, uint32_t))
                 SLOT(ip, 384))(id, length, new_buffer);
            } else if (old_buffer != 0) {
                ((void (*)(uint32_t))SLOT(ip, 216))(old_buffer);
            }

            status = 0;
        }
    }

complete:
    ((void (*)(uint32_t, uint32_t))SLOT(r_ip_funcs_p, 1208))(opcode, status);
    return 0;
}
