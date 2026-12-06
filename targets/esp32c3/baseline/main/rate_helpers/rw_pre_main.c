/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void *r_h4tl_eif_p;
extern void *sdk_cfg_priv_opts;
extern uint8_t g_bt_plf_log_level[];

extern void btdm_rom_ref_init(void);
extern void rw_em_show(void);
extern int ets_printf(const char *, ...);

typedef void (*void_fn)(void);
typedef const uint8_t *(*get_config_fn)(void);
typedef void (*module_setup_fn)(uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*module_init_fn)(uint32_t);

uint32_t rw_pre_main(void)
{
    btdm_rom_ref_init();
    rw_em_show();

    ((void_fn)r_plf_funcs_p[44])();
    ((void_fn)r_plf_funcs_p[48])();
    ((void_fn)r_plf_funcs_p[35])();

    /* These bytes are relative to the symbol, not to its stored pointer. */
    const uintptr_t opts = (uintptr_t)&sdk_cfg_priv_opts;
    if (*(const uint8_t *)(opts + 9u) != 0)
        ((void_fn)r_plf_funcs_p[20])();

    if (*(const uint8_t *)(opts + 8u) != 0)
        ((module_setup_fn)r_modules_funcs_p[144])(4u, 2048u);

    if (((get_config_fn)r_plf_funcs_p[14])()[23] == 0) {
        void **h4 = (void **)r_h4tl_eif_p;
        if (h4 != 0) {
            ((void_fn)h4[3])();
        } else {
            const uint8_t *level = g_bt_plf_log_level;
            uint32_t bits = (uint32_t)level[0]
                          | ((uint32_t)level[1] << 8)
                          | ((uint32_t)level[2] << 16)
                          | ((uint32_t)level[3] << 24);
            if (bits != 0 && bits < UINT32_C(0x80000000))
                ets_printf("H4TL EIF not registered\n");

            ((assert_fn)r_plf_funcs_p[2])(0u, "arch_main.c", 1233u);
        }
    } else if (((get_config_fn)r_plf_funcs_p[14])()[23] == 1) {
        ((void_fn)r_plf_funcs_p[51])();
    }

    ((void_fn)r_plf_funcs_p[37])();
    return ((module_init_fn)r_modules_funcs_p[159])(0u);
}
