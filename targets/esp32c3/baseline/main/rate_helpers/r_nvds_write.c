/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t nvds_env[];
extern void **r_plf_funcs_p;

typedef void (*nvds_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*nvds_write_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);

static inline uint32_t nvds_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_nvds_write(uint32_t offset, uint32_t length, uint32_t source)
{
    uint32_t end = offset + length;

    if (end > nvds_load_le32(nvds_env + 16)) {
        nvds_assert_fn report = (nvds_assert_fn)r_plf_funcs_p[2];
        report(0, "nvds.c", 478);
    }

    uint32_t base = nvds_load_le32(nvds_env + 12);
    void **funcs = r_plf_funcs_p;
    uint32_t selector = nvds_env[20];
    nvds_write_fn write = (nvds_write_fn)funcs[25];

    return write(selector, base + offset, length, source, 0);
}
