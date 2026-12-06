/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef const uint8_t *(*get_platform_config_fn)(void);
typedef uint32_t (*match_address_fn)(uint32_t, const uint8_t *);
typedef uint8_t *activity_table_ptr __attribute__((__may_alias__));

static uint8_t activity_limit(void)
{
    return ((get_platform_config_fn)r_plf_funcs_p[14])()[13];
}

static const uint8_t *activity_at(uint32_t offset)
{
    const uint8_t *env = (const uint8_t *)p_llm_env;
    return *(const activity_table_ptr *)(env + 8) + offset;
}

uint32_t r_llm_is_dev_synced(uint32_t address, uint32_t address_type,
                            uint32_t sid)
{
    uint8_t index = 0;

    while (index < activity_limit()) {
        uint32_t offset = (uint32_t)index * 68u;
        const uint8_t *activity = activity_at(offset);

        if (activity[64] == 15u &&
            ((match_address_fn)r_modules_funcs_p[0])(address, activity + 4)) {
            activity = activity_at(offset);
            if (((address_type ^ activity[65]) & 1u) == 0u &&
                activity[40] == sid)
                break;
        }

        ++index;
    }

    return (uint32_t)(index < activity_limit());
}
