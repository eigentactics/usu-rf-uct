/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;

typedef void (*mesh_tbtt_callback_t)(uint32_t, uint32_t, uint32_t *);

/* Retail loads a word from g_mesh_init_ps_type and reads slot 30 of the
   esp_mesh_quick_funcs table at the symbol itself. */
extern const volatile uint32_t mesh_init_ps_word
    __asm__("g_mesh_init_ps_type");
extern mesh_tbtt_callback_t volatile mesh_quick_slots[]
    __asm__("esp_mesh_quick_funcs");

uint32_t pm_mesh_set_next_tbtt(void)
{
    uint32_t started = g_mesh_is_started;

    if (started == 0 || g_mesh_is_root != 0 || mesh_init_ps_word == 0)
        return 0;

    mesh_tbtt_callback_t callback = mesh_quick_slots[30];
    uint32_t out = 0;

    callback(g_pm.beacon_interval, g_pm.dtim_period, &out);
    return started;
}
