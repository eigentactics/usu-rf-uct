/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original routine accesses offsets 0 through 24, including bytes
   beyond the 16-byte symbol size in the supplied declarations. */
extern uint8_t esp_mesh_ps_duty[];
extern uint32_t g_mesh_is_root;
extern void **g_osi_funcs_p;
extern void wifi_get_macaddr(unsigned int interface, uint8_t *mac);

uint32_t mesh_nwk_duty_set_master_identity(uint32_t arg0, uint32_t arg1,
                                          uint32_t arg2, uint32_t arg3,
                                          uint32_t arg4)
{
    volatile uint8_t *const duty = esp_mesh_ps_duty;
    uint8_t flags = duty[0];
    (void)arg3;

    duty[3] = (uint8_t)arg1;
    duty[0] = (uint8_t)(flags | 0x80u);
    duty[4] = (uint8_t)(arg1 >> 8);
    duty[5] = (uint8_t)(arg1 >> 16);
    duty[2] = (uint8_t)arg0;
    duty[6] = (uint8_t)(arg1 >> 24);

    wifi_get_macaddr(1u, esp_mesh_ps_duty + 7);

    uint32_t sequence = duty[13];
    duty[15] = (uint8_t)arg2;
    unsigned char is_root = *(const volatile unsigned char *)&g_mesh_is_root;
    duty[13] = (uint8_t)(sequence + 1u + arg4);

    if (is_root != 0 && (arg1 & UINT32_C(0x80000000)) != 0) {
        duty[14] = (uint8_t)arg0;
        duty[15] = 0;
    }

    duty[16] = (uint8_t)(duty[16] & 0xfcu);

    typedef uint64_t (*osi_time_fn)(void);
    uint64_t stamp = ((osi_time_fn)g_osi_funcs_p[264u / 4u])();

    duty[18] = (uint8_t)(stamp >> 8);
    duty[19] = (uint8_t)(stamp >> 16);
    duty[17] = (uint8_t)stamp;
    duty[21] = (uint8_t)(stamp >> 32);
    duty[22] = (uint8_t)(stamp >> 40);
    duty[20] = (uint8_t)(stamp >> 24);
    duty[23] = (uint8_t)(stamp >> 48);
    duty[24] = (uint8_t)(stamp >> 56);

    return 0;
}
