/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;
extern uint32_t emi_reset_em_mapping_by_offset(uint32_t offset);

typedef const uint8_t *(*platform_config_fn)(void);

static uint16_t load_mapping_offset(unsigned int index)
{
    const uint8_t *p = (const uint8_t *)p_ble_util_buf_env + 8u * index + 12u;
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

uint32_t ble_util_buf_reset(void)
{
    for (unsigned int i = 0; i < 12u; ++i) {
        platform_config_fn get_config = (platform_config_fn)r_plf_funcs_p[14];
        const uint8_t *config = get_config();

        if (i >= config[16])
            emi_reset_em_mapping_by_offset(load_mapping_offset(32u + i));
    }

    for (unsigned int i = 44u; i < 53u; ++i)
        emi_reset_em_mapping_by_offset(load_mapping_offset(i));

    return emi_reset_em_mapping_by_offset(load_mapping_offset(53u));
}
