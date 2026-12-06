/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

extern uint32_t adv_itf_version_is_legacy(void);
extern uint32_t llm_hdl_to_id(uint32_t kind, uint32_t handle);
extern uint32_t bt_controller_txpwr_index_2_level(uint32_t table,
                                                 uint32_t index);

typedef const uint8_t *(*config_get_fn)(void);
typedef uint32_t (*power_index_get_fn)(uint32_t, uint32_t);
typedef const uint8_t *(*power_config_get_fn)(uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t ble_txpwr_get(uint32_t type, uint32_t handle)
{
    if (type > 4 || r_plf_funcs_p == 0)
        return 255;

    const uint8_t *config = ((config_get_fn)r_plf_funcs_p[14])();
    if ((config[12] & 1u) == 0)
        return 255;

    uint32_t selector = 255;
    uint32_t id = 255;

    switch (type) {
    case 1:
        if (adv_itf_version_is_legacy() != 0 || handle == 0xffffu) {
            selector = 4;
        } else {
            id = llm_hdl_to_id(0, handle);
            config = ((config_get_fn)r_plf_funcs_p[14])();
            if (id >= config[13])
                return 255;
        }
        break;
    case 2:
        selector = 8;
        break;
    case 3:
        selector = 14;
        break;
    case 4:
        if (handle == 0xffffu) {
            selector = 2;
        } else {
            id = llm_hdl_to_id(3, handle);
            config = ((config_get_fn)r_plf_funcs_p[14])();
            if (id >= config[13])
                return 255;
        }
        break;
    default:
        break;
    }

    uint32_t index =
        ((power_index_get_fn)r_modules_funcs_p[130])(selector, id);
    const uint8_t *power_config =
        ((power_config_get_fn)r_plf_funcs_p[60])(index);

    return bt_controller_txpwr_index_2_level(load_le32(power_config + 12),
                                            index);
}
