/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *p_llm_env;

uint32_t r_llm_scan_sync_acad_attach(uint32_t activity_id,
                                    uint32_t acad_length,
                                    uint32_t acad_offset)
{
    typedef const uint8_t *(*config_fn)(uint32_t, uint32_t, uint32_t);
    config_fn get_config = (config_fn)r_plf_funcs_p[14];
    const uint8_t *config = get_config(activity_id, acad_length, acad_offset);

    if (activity_id >= config[13])
        return 2;

    const uint8_t *env = (const uint8_t *)p_llm_env;
    uint8_t *activities = *(uint8_t *const *)(env + 8);
    uint8_t *activity = activities + 68u * activity_id;

    if (activity[64] != 15u)
        return 2;

    activity[41] = (uint8_t)acad_length;
    *(uint16_t *)(activity + 42) = (uint16_t)acad_offset;
    return 0;
}
