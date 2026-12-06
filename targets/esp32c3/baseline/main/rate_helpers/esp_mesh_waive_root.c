/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint8_t g_mesh_ext_vote_state[28];
extern uint32_t g_mesh_cfg_vote_percent;

extern uint32_t mesh_waive_root(uint32_t, void *, uint32_t);

/* RV32 ILP32 soft-float passes single-precision operands as raw words. */
extern int compare_le_sf(uint32_t, uint32_t) __asm__("__lesf2");
extern int compare_gt_sf(uint32_t, uint32_t) __asm__("__gtsf2");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int32_t alias_i32 __attribute__((__may_alias__));

uint32_t esp_mesh_waive_root(void *config, void *mode, uint32_t unused)
{
    (void)unused;

    if (*(const unsigned char *)&g_mesh_is_root == 0)
        return 0x4006u;

    if ((*(const alias_u32 *)g_mesh_ext_vote_state & 5u) != 4u)
        return 0x4016u;

    if (config != 0) {
        const unsigned char *bytes = config;
        uint32_t vote_percent = *(const alias_u32 *)bytes;

        if (compare_le_sf(vote_percent, 0u) <= 0)
            return 0x4008u;
        if (compare_gt_sf(vote_percent, 0x3f800000u) > 0)
            return 0x4008u;

        g_mesh_cfg_vote_percent = vote_percent;

        if (bytes[4] != 0)
            return 0x4005u;
        if (*(const alias_i32 *)(bytes + 8) <= 14)
            return 0x4008u;
    }

    if ((uintptr_t)mode != 1u)
        return 0x4008u;

    return mesh_waive_root(1u, config, 1u);
}
