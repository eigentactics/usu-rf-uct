/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* ROM data pointers (esp32c3.rom.ld) to the library's state. */
extern struct coex_env *coex_env_ptr;
extern struct coex_schm_env *coex_schm_env_ptr;
extern uint8_t *coex_pti_tab_ptr;
extern struct coex_param *g_coex_param_ptr;

static bool s_coex_rom_data_init;

void coex_rom_data_init(void)
{
    if (s_coex_rom_data_init)
        return;

    coex_env_ptr = &coex_env;
    coex_schm_env_ptr = &coex_schm_env;
    coex_pti_tab_ptr = coex_pti_tab;
    g_coex_param_ptr = &g_coex_param;
    s_coex_rom_data_init = true;
}
