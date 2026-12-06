/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original code also accesses the byte at offset 16 from this symbol. */
extern uint8_t esp_mesh_ps_duty[];
extern void **g_osi_funcs_p;

extern const char *dutytype2str(int);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void mesh_nwk_duty_post_event(unsigned, unsigned, void *);

uint32_t mesh_nwk_duty_clr_master_identity(void *identity)
{
    volatile uint8_t *p = identity;
    volatile uint8_t *duty = esp_mesh_ps_duty;
    uint8_t flags = p[0];

    p[15] = 0;
    p[0] = (uint8_t)(flags & 0x7f);
    p[2] = p[14];
    p[3] = 0xfe;
    p[4] = 0xff;
    p[5] = 0xff;
    p[6] = 0xff;
    p[13] = (uint8_t)(p[13] + 1u);

    int64_t (*get_time)(void) = (int64_t (*)(void))g_osi_funcs_p[66];
    uint64_t time = (uint64_t)get_time();

    p[18] = (uint8_t)(time >> 8);
    p[19] = (uint8_t)(time >> 16);
    p[22] = (uint8_t)(time >> 40);
    p[23] = (uint8_t)(time >> 48);
    uint8_t state = duty[16];
    p[17] = (uint8_t)time;
    duty[16] = (uint8_t)(state & 0xfc);

    unsigned mac0 = p[7];
    unsigned mac1 = p[8];
    unsigned mac2 = p[9];
    unsigned mac3 = p[10];
    p[20] = (uint8_t)(time >> 24);
    int type = p[0];
    p[21] = (uint8_t)(time >> 32);
    p[24] = (uint8_t)(time >> 56);
    unsigned mac4 = p[11];
    unsigned mac5 = p[12];

    const char *type_name = dutytype2str(type);

    int root_duty = p[14];
    uint32_t duration = p[3];
    int rule = p[15];
    duration |= (uint32_t)p[4] << 8;
    duration |= (uint32_t)p[5] << 16;
    duration |= (uint32_t)p[6] << 24;
    int network_duty = p[2];
    int update = p[13];

    wifi_log(1u, 0x10000u, 3u,
             "(expire)master(%02x:%02x:%02x:%02x:%02x:%02x) timeout, "
             "type:%s, update:%d, nwk[duty:%d, duration_mins:%d, rule:%d], "
             "root_nwk_duty:%d",
             mac0, mac1, mac2, mac3, mac4, mac5, type_name, update,
             network_duty, (int)(int32_t)duration, rule, root_duty);
    mesh_nwk_duty_post_event(0u, 0u, esp_mesh_ps_duty);
    return 0;
}
