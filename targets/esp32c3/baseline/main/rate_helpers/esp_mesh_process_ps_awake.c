/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint8_t g_mesh_ie[58];
extern uint8_t mesh_ps_control[80];
extern uint8_t ps_control_timer[20];
extern void **g_osi_funcs_p;

extern int32_t esp_mesh_get_layer(void);
extern int32_t esp_mesh_get_child_num(void);
extern void mesh_ps_control_set_awake(void *);
extern void esp_mesh_push_to_ps_tx_queue(uint32_t);
extern void mesh_ps_control_get_min_duty(void *, uint8_t *, uint8_t *);

typedef uint16_t mesh_u16_alias __attribute__((__may_alias__));
typedef uint32_t mesh_u32_alias __attribute__((__may_alias__));

static inline uint8_t mesh_root_byte(void)
{
    return *(const volatile unsigned char *)&g_mesh_is_root;
}

uint32_t esp_mesh_process_ps_awake(uint32_t interval, uint32_t duty)
{
    if (mesh_root_byte() != 0 && g_mesh_ie[17] == 0)
        return 0;

    uint8_t layer = (uint8_t)esp_mesh_get_layer();
    uint8_t children = g_mesh_ie[17];
    if (children != 0)
        children = (uint8_t)esp_mesh_get_child_num();

    uint8_t *control = mesh_ps_control;
    volatile uint8_t *bytes = control;
    void *const volatile *osi = g_osi_funcs_p;
    uint64_t (*get_time)(void) = (uint64_t (*)(void))osi[264 / 4];

    bytes[12] = 0;
    uint64_t now = get_time();
    uint8_t is_root = mesh_root_byte();

    *(volatile mesh_u32_alias *)(control + 16) = (uint32_t)now;
    *(volatile mesh_u32_alias *)(control + 20) = (uint32_t)(now >> 32);
    *(volatile mesh_u16_alias *)(control + 30) = (uint16_t)interval;
    bytes[32] = is_root ? 100 : (uint8_t)duty;
    bytes[26] = (uint8_t)(layer - 1) <= 1 ? 100 : bytes[24];
    bytes[4] = children;

    mesh_ps_control_set_awake(control);
    esp_mesh_push_to_ps_tx_queue(12);
    esp_mesh_push_to_ps_tx_queue(13);

    *(volatile mesh_u32_alias *)control = UINT32_C(0xffff0000);
    mesh_ps_control_get_min_duty(control, control + 2, control + 3);

    uint32_t min_duty = bytes[2];
    if (min_duty != 100) {
        uint32_t period = interval << 10;
        int32_t awake = (int32_t)(period * min_duty) / 100;

        osi = g_osi_funcs_p;
        void (*disarm)(void *) = (void (*)(void *))osi[228 / 4];
        disarm(ps_control_timer);

        osi = g_osi_funcs_p;
        void (*arm_us)(void *, uint32_t, bool) =
            (void (*)(void *, uint32_t, bool))osi[240 / 4];
        arm_us(ps_control_timer, (uint32_t)awake, false);

        *(volatile mesh_u32_alias *)(control + 8) = period - (uint32_t)awake;
    }

    return 0;
}
