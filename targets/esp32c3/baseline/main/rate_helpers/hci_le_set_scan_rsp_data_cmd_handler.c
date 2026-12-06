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

typedef uint8_t *adv_array_ptr __attribute__((__may_alias__));
typedef uint16_t adv_halfword __attribute__((__may_alias__));

static uint8_t *adv_record(uint8_t id)
{
    uint8_t *env = p_llm_env;
    uint8_t *base = *(adv_array_ptr volatile *)(env + 8);
    return base + 68u * id;
}

uint32_t hci_le_set_scan_rsp_data_cmd_handler(void *parameter, uint32_t opcode)
{
    const uint8_t *cmd = parameter;
    uint8_t *env = p_llm_env;
    uint8_t mode = *(volatile uint8_t *)(env + 215);
    void **ip = r_ip_funcs_p;
    uint32_t status = 12;
    uint8_t id;
    uint8_t *record;
    uint16_t old_handle;
    uint32_t new_handle = 0;
    uint32_t length;
    uint8_t state;

    if (mode == 2)
        goto complete;

    *(volatile uint8_t *)(env + 215) = 1;
    length = *(const volatile uint8_t *)cmd;
    status = 18;
    if (length > 31)
        goto complete;

    uint32_t lookup = ((uint32_t (*)(uint32_t, uint32_t))ip[1348 / 4])(255, 0);
    id = (uint8_t)lookup;
    if (lookup == 255) {
        status = ((uint32_t (*)(uint8_t *))r_ip_funcs_p[1196 / 4])(&id);
        if (status != 0)
            goto complete;
        ((void (*)(uint32_t))r_ip_funcs_p[1356 / 4])(id);
    }

    record = adv_record(id);
    length = *(const volatile uint8_t *)cmd;
    old_handle = *(volatile adv_halfword *)(record + 50);
    ip = r_ip_funcs_p;

    if (length != 0) {
        new_handle = ((uint32_t (*)(uint32_t))ip[212 / 4])(length);
        status = 7;
        if (new_handle == 0)
            goto complete;

        void **plf = r_plf_funcs_p;
        size_t copy_length = *(const volatile uint8_t *)cmd;
        void *destination = ((void *(*)(uint32_t))plf[188 / 4])(new_handle);
        memcpy(destination, cmd + 1, copy_length);
    }

    record = adv_record(id);
    *(volatile adv_halfword *)(record + 50) = (uint16_t)new_handle;
    length = *(const volatile uint8_t *)cmd;
    state = *(volatile uint8_t *)(record + 64);
    ip = r_ip_funcs_p;
    *(volatile adv_halfword *)(record + 52) = (uint16_t)length;

    if (state == 2) {
        ((void (*)(uint32_t, uint32_t, uint32_t))ip[476 / 4])
            (id, length, new_handle);
    } else if (old_handle != 0) {
        ((void (*)(uint32_t))ip[216 / 4])(old_handle);
    }
    status = 0;

complete:
    ((void (*)(uint32_t, uint32_t))r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
