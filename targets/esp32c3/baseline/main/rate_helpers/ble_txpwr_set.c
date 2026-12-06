/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t adv_itf_version_is_legacy(void);
extern uint32_t llm_hdl_to_id(uint32_t kind, uint32_t handle);

typedef const volatile uint8_t *(*get_config_fn)(void);
typedef uint32_t (*dispatch_fn)(uint32_t command, uint8_t *data,
                                uint32_t length, uint32_t flag);

uint32_t ble_txpwr_set(uint32_t type, uint32_t handle, uint32_t level)
{
    const volatile uint8_t *config = ((get_config_fn)r_plf_funcs_p[14])();
    uint32_t id = config[13];

    if (type > 4u)
        return (uint32_t)-1;
    if (level > 15u)
        return (uint32_t)-2;

    uint32_t kind;
    if (type == 1u) {
        kind = adv_itf_version_is_legacy();
        if (kind != 0u || handle == 0xffffu)
            goto dispatch;
    } else {
        if (handle == 0xffffu || type != 4u)
            goto dispatch;
        kind = 3u;
    }

    id = llm_hdl_to_id(kind, handle);
    config = ((get_config_fn)r_plf_funcs_p[14])();
    if (id >= config[13])
        return (uint32_t)-4;

dispatch:
    ;
    void **plf = r_plf_funcs_p;
    if (!plf || ((((get_config_fn)plf[14])()[12] & 1u) == 0u))
        return (uint32_t)-3;

    uint8_t data[3] = { (uint8_t)type, (uint8_t)id, (uint8_t)level };
    return ((dispatch_fn)r_plf_funcs_p[10])(11u, data, 3u, 1u);
}
