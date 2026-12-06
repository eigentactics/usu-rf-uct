/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;
/* The original code reads through byte 24 of this symbol. */
extern uint8_t esp_mesh_ps_duty[];
extern uint8_t esp_mesh_remain_nwk_duty[15];

extern uint32_t mesh_nwk_duty_check_duration_expire(uint32_t, uint32_t,
                                                    uint32_t);
extern uint32_t mesh_nwk_duty_process_remaining(uint8_t *, uint32_t, uint32_t);
extern void mesh_nwk_duty_clr_master_identity(uint8_t *);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_root_process_duty_duration_expire(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3,
    uint32_t arg4, uint32_t arg5, uint32_t arg6)
{
    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;
    (void)arg4;
    (void)arg5;
    (void)arg6;

    if (*(const unsigned char *)&g_mesh_is_root == 0)
        return 0;

    uint32_t word0 = load_le32(esp_mesh_ps_duty + 3);
    uint32_t word1 = load_le32(esp_mesh_ps_duty + 17);
    uint32_t word2 = load_le32(esp_mesh_ps_duty + 21);

    if (mesh_nwk_duty_check_duration_expire(word0, word1, word2) != 0 &&
        mesh_nwk_duty_process_remaining(esp_mesh_remain_nwk_duty, 0, 0) != 0)
        mesh_nwk_duty_clr_master_identity(esp_mesh_ps_duty);

    return 0;
}
