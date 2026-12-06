/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef void (*ccm_assert_fn)(uint32_t, int32_t, const char *, uint32_t);
typedef void (*ccm_xor_fn)(uint8_t *, const uint8_t *, const uint8_t *,
                           uint32_t, uint32_t);
typedef uint32_t (*ccm_process_fn)(void *, const uint8_t *, const uint8_t *);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_aes_ccm_continue(void *env)
{
    uint8_t *p = env;
    uint32_t flags = p[81];
    uint8_t *block;

    if ((flags & 2u) == 0u) {
        uint8_t counter = 0;

        if ((flags & 16u) == 0u)
            counter = (uint8_t)(p[46] + 1u);

        block = p + 47;
        p[62] = 1;
        p[47] = counter;
        p[48] = 0;
    } else if ((flags & 16u) != 0u) {
        int32_t encoded_tag;
        uint32_t payload_length;

        p[62] = (uint8_t)((p[62] & 63u) | (p[79] != 0 ? 64u : 0u));
        encoded_tag = ((int32_t)p[80] - 2) / 2;
        if ((((uint32_t)encoded_tag << 3) & ~(uint32_t)56) != 0u)
            ((ccm_assert_fn)r_plf_funcs_p[12 / 4])(
                56, encoded_tag, "aes_ccm.c", 207);

        encoded_tag = ((int32_t)p[80] - 2) / 2;
        p[62] = (uint8_t)((p[62] & 192u) |
                          ((uint32_t)encoded_tag << 3) | 1u);

        payload_length = (uint32_t)p[44] | ((uint32_t)p[45] << 8);
        block = p + 47;
        p[47] = (uint8_t)payload_length;
        p[48] = (uint8_t)(payload_length >> 8);
    } else {
        block = p + 63;
        if ((flags & 4u) != 0u) {
            uint32_t index = p[46];
            uint32_t src_offset;
            uint32_t dst_offset;
            uint32_t count;
            int32_t remaining;
            const uint8_t *src;

            if (index == 0u) {
                uint16_t length_prefix = (uint16_t)((uint32_t)p[79] << 8);

                ((ccm_xor_fn)r_modules_funcs_p[776 / 4])(
                    block, block, (const uint8_t *)&length_prefix, 2, 0);
                src_offset = 0;
                dst_offset = 2;
                count = 14;
            } else {
                src_offset = index * 16u - 2u;
                dst_offset = 0;
                count = 16;
            }

            remaining = (int32_t)p[79] - (int32_t)src_offset;
            if (remaining < (int32_t)count)
                count = (uint8_t)remaining;

            src = (const uint8_t *)(uintptr_t)(load_le32(p + 32) + src_offset);
            ((ccm_xor_fn)r_modules_funcs_p[776 / 4])(
                block, block, src, count, dst_offset);
        }
    }

    return ((ccm_process_fn)r_modules_funcs_p[804 / 4])(
        env, (const uint8_t *)(uintptr_t)load_le32(p + 28), block);
}
