/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *p_llm_env;

typedef const uint8_t *(*platform_get_config_fn)(void);
typedef uint8_t *activity_table_ptr __attribute__((__may_alias__));
typedef uint16_t activity_field16 __attribute__((__may_alias__));

uint32_t r_llm_scan_sync_acad_detach(uint32_t activity_id)
{
    platform_get_config_fn get_config =
        (platform_get_config_fn)r_plf_funcs_p[56 / sizeof(void *)];
    const uint8_t *config = get_config();

    if (activity_id >= config[13])
        return 2;

    uint8_t *env = (uint8_t *)p_llm_env;
    uint8_t *activities = *(activity_table_ptr *)(env + 8);
    uint8_t *activity = activities + 68u * activity_id;

    if (activity[64] != 15)
        return 2;

    *(volatile activity_field16 *)(activity + 42) = 0x00ffu;
    return 0;
}
