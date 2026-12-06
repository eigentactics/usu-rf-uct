/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern uint32_t bt_controller_txpwr_level_2_index(uint32_t, uint32_t);

typedef uint8_t *(*platform_getter_fn)(void);
typedef void (*module_setter_fn)(uint32_t, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static void set_module_power(uint32_t slot, uint32_t index)
{
    ((module_setter_fn)r_modules_funcs_p[124])(slot, index);
}

uint32_t ble_txpwr_set_inter(uint32_t type, uint32_t handle, uint32_t level)
{
    if (type > 4)
        return UINT32_MAX;
    if (level > 15)
        return UINT32_MAX - 1u;

    void **platform = r_plf_funcs_p;
    if (platform == 0)
        return UINT32_MAX - 2u;

    const uint8_t *config = ((platform_getter_fn)platform[14])();
    if ((config[12] & 1u) == 0)
        return UINT32_MAX - 2u;

    const uint8_t *power_config =
        ((platform_getter_fn)r_plf_funcs_p[60])();
    uint32_t index =
        bt_controller_txpwr_level_2_index(load_le32(power_config + 12), level);

    switch (type) {
    case 0: {
        uint8_t *state = ((platform_getter_fn)r_plf_funcs_p[61])();
        state[1] = (uint8_t)index;
        break;
    }
    case 1:
    case 4:
        config = ((platform_getter_fn)r_plf_funcs_p[14])();
        if (handle < config[13]) {
            ((module_setter_fn)r_modules_funcs_p[127])(handle, index);
        } else if (type == 1) {
            set_module_power(4, index);
            set_module_power(5, index);
            set_module_power(6, index);
        } else {
            set_module_power(2, index);
            set_module_power(3, index);
        }
        break;
    case 2:
        set_module_power(8, index);
        set_module_power(9, index);
        set_module_power(10, index);
        set_module_power(11, index);
        break;
    case 3:
        set_module_power(14, index);
        set_module_power(15, index);
        break;
    }

    return 0;
}
