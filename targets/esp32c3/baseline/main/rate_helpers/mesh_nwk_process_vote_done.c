/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_root_fixed;
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_ie[58];
extern uint8_t s_mesh_rcandidate[10];
extern void *g_mesh_chain;
extern uint32_t s_vote_scan_times;

extern void mesh_set_root_candidate_ie(uint32_t, uint32_t, uint32_t, uint32_t);
extern void esp_wifi_vnd_mesh_set(void *, void *);
extern void candidate_monitor_timer_start(uint32_t, uint32_t);
extern void *mesh_vote_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t mesh_nwk_process_vote_done(void *arg0, void *arg1,
                                   void *arg2, void *arg3)
{
    volatile uint8_t *const ie = g_mesh_ie;
    volatile uint8_t *const vote_state = g_mesh_ext_vote_state;

    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (g_is_root_fixed == 0) {
        uint8_t state = vote_state[0];
        uint8_t flags = ie[30];

        vote_state[0] = (uint8_t)((state & 0xf8u) | 0x04u);
        ie[30] = (uint8_t)(flags & 0xfdu);

        *(volatile alias_u32 *)(s_mesh_rcandidate + 4) = 0;
        *(volatile alias_u32 *)(s_mesh_rcandidate + 0) = 0;
        *(volatile alias_u16 *)(s_mesh_rcandidate + 8) = 0;
        ie[50] = 0;
        ((volatile uint8_t *)s_mesh_rcandidate)[6] = 0x88u;

        mesh_set_root_candidate_ie(0, 0, 0, 1);

        ie[46] = 0;
        ie[47] = 0;
        ie[48] = 0;
        ie[49] = 0;
        ie[45] = 0;
    }

    ie[30] = (uint8_t)(ie[30] & 0xefu);
    esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);

    s_vote_scan_times = 0;
    mesh_vote_memset(g_mesh_ext_vote_state + 4, 0, 24);

    if (*(const volatile alias_u32 *)((const uint8_t *)arg0 + 4) != 6u)
        candidate_monitor_timer_start(32, 0);

    return 0;
}
