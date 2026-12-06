/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef const uint8_t *(*get_config_fn)(void);
typedef uint32_t (*compare_device_fn)(uint32_t, const uint8_t *);
typedef uint8_t *entry_base_ptr __attribute__((__may_alias__));

static uint8_t connection_limit(void)
{
    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[14];
    return get_config()[13];
}

static uint8_t *connection_entry(uint32_t offset)
{
    const uint8_t *env = (const uint8_t *)p_llm_env;
    return *(const entry_base_ptr *)(env + 8) + offset;
}

uint32_t r_llm_is_dev_connected(uint32_t device, uint32_t address_type)
{
    uint8_t index = 0;

    while (index < connection_limit()) {
        uint32_t offset = (uint32_t)index * 68u;
        const uint8_t *entry = connection_entry(offset);

        if (entry[64] == 9u) {
            compare_device_fn compare_device =
                (compare_device_fn)r_modules_funcs_p[0];

            if (compare_device(device, entry + 4) != 0u) {
                entry = connection_entry(offset);
                if (((address_type ^ entry[65]) & 1u) == 0u)
                    break;
            }
        }

        index = (uint8_t)(index + 1u);
    }

    return (uint32_t)(index < connection_limit());
}
