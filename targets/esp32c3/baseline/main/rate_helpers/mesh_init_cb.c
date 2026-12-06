/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_mesh_parent_candidate[184];
extern uint8_t s_mesh_roots_ie_life[32];
extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint32_t s_mesh_conflict_roots;
extern uint8_t s_ps_parent_duty;
extern uint8_t s_ps_device_duty;
extern uint8_t s_ps_parent_duty_type;
extern uint8_t s_ps_device_duty_type;
extern uint8_t esp_mesh_remain_nwk_duty[15];

/* Use a separate C name so all three calls remain external calls. */
extern void *mesh_memset(void *, int, size_t) __asm__("memset");

/* Model the RV32 register handoff: the last memset leaves a0 live,
   and the callback returns the a0 left by the initializer. */
extern uint32_t mesh_quick_init_a0(void *) __asm__("esp_mesh_quick_funcs_init");

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef uint16_t mesh_halfword_t __attribute__((__may_alias__));

uint32_t mesh_init_cb(void)
{
    mesh_memset(s_mesh_parent_candidate, 0, sizeof s_mesh_parent_candidate);
    mesh_memset(s_mesh_roots_ie_life, 0, sizeof s_mesh_roots_ie_life);
    void *a0 = mesh_memset(wifi_vnd_ext_mesh_roots, 0,
                           sizeof wifi_vnd_ext_mesh_roots);

    s_mesh_conflict_roots = 0;
    uint32_t result = mesh_quick_init_a0(a0);

    s_ps_parent_duty = 0;
    s_ps_device_duty = 0;
    s_ps_parent_duty_type = 0;
    s_ps_device_duty_type = 0;

    uint8_t *duty = esp_mesh_remain_nwk_duty;
    *(volatile mesh_word_t *)(duty + 0) = 0;
    *(volatile mesh_word_t *)(duty + 4) = 0;
    *(volatile mesh_word_t *)(duty + 8) = 0;
    *(volatile mesh_halfword_t *)(duty + 12) = 0;
    *(volatile uint8_t *)(duty + 14) = 0;

    return result;
}
