/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;
extern void *r_hli_funcs_p;
extern void *btdm_env_p;
extern void *g_waking_sleeping_sem;

extern uint8_t rwip_param[];
extern uint8_t rwip_rst_state[];
extern uint8_t rwip_rf[];
extern uint8_t btdm_pwr_state[];

extern void esp_vshci_init(uint8_t);
extern void bb_int_init(uint8_t);
extern void rtp_pwr_tbl_desc_init(void);

typedef uint32_t word32 __attribute__((__may_alias__));
typedef uint16_t word16 __attribute__((__may_alias__));

typedef void (*void_fn)(void);
typedef void (*state_fn)(uint8_t);
typedef void (*buffer_fn)(uint8_t, void *, uint16_t);
typedef void (*rf_fn)(void *);
typedef const uint8_t *(*config_fn)(void);
typedef uint32_t (*query_fn)(uint32_t);
typedef void (*mode_fn)(uint32_t, uint32_t);
typedef uint32_t (*sem_fn)(void *);

#define SLOT(table, offset) ((table)[(offset) / 4u])
#define WORD_AT(base, offset) (*(volatile word32 *)((base) + (offset)))
#define HALF_AT(base, offset) (*(const volatile word16 *)((base) + (offset)))

uint32_t r_rwip_init(void)
{
    void **modules = r_modules_funcs_p;
    volatile uint8_t *reset_state = rwip_rst_state;
    uint8_t *env;
    uint32_t optional_size;
    void_fn hli_start;
    state_fn hli_init;

    WORD_AT(rwip_param, 0) = (uintptr_t)SLOT(modules, 572);
    WORD_AT(rwip_param, 4) = (uintptr_t)SLOT(modules, 600);
    WORD_AT(rwip_param, 8) = (uintptr_t)SLOT(modules, 564);
    *reset_state = 0;
    ((void_fn)SLOT(modules, 308))();

    env = btdm_env_p;
    ((buffer_fn)SLOT(r_modules_funcs_p, 292))(
        0, (void *)(uintptr_t)WORD_AT(env, 0), HALF_AT(env, 4));

    env = btdm_env_p;
    optional_size = WORD_AT(env, 28);
    if (optional_size != 0) {
        ((buffer_fn)SLOT(r_modules_funcs_p, 292))(
            1, (void *)(uintptr_t)WORD_AT(env, 24), (uint16_t)optional_size);
    }

    env = btdm_env_p;
    ((buffer_fn)SLOT(r_modules_funcs_p, 292))(
        2, (void *)(uintptr_t)WORD_AT(env, 8), HALF_AT(env, 12));

    env = btdm_env_p;
    ((buffer_fn)SLOT(r_modules_funcs_p, 292))(
        3, (void *)(uintptr_t)WORD_AT(env, 16), HALF_AT(env, 20));

    ((state_fn)SLOT(r_modules_funcs_p, 616))(*reset_state);
    esp_vshci_init(*reset_state);
    ((void_fn)SLOT(r_modules_funcs_p, 448))();
    ((void_fn)SLOT(r_modules_funcs_p, 492))();
    rtp_pwr_tbl_desc_init();
    ((rf_fn)SLOT(r_modules_funcs_p, 556))(rwip_rf);

    if (((config_fn)SLOT(r_plf_funcs_p, 240))()[32] != 0)
        ((state_fn)SLOT(r_modules_funcs_p, 888))(*reset_state);

    if (((config_fn)SLOT(r_plf_funcs_p, 56))()[23] == 0) {
        mode_fn set_mode = (mode_fn)SLOT(r_modules_funcs_p, 96);
        uint32_t value = ((query_fn)SLOT(r_plf_funcs_p, 24))(0);
        set_mode(0, value);
    } else {
        if (((config_fn)SLOT(r_plf_funcs_p, 56))()[23] == 1)
            ((void_fn)SLOT(r_plf_funcs_p, 216))();
    }

    ((state_fn)SLOT(r_ip_funcs_p, 1852))(*reset_state);
    ((state_fn)SLOT(r_ip_funcs_p, 132))(*reset_state);

    hli_start = (void_fn)SLOT((void **)r_hli_funcs_p, 12);
    if (hli_start != 0)
        hli_start();

    hli_init = (state_fn)SLOT((void **)r_hli_funcs_p, 8);
    if (hli_init != 0)
        hli_init(*reset_state);

    ((state_fn)SLOT(r_ip_funcs_p, 296))(*reset_state);
    bb_int_init(*reset_state);
    ((state_fn)SLOT(r_modules_funcs_p, 668))(*reset_state);
    ((state_fn)SLOT(r_modules_funcs_p, 648))(1);

    *reset_state = 1;
    WORD_AT(btdm_pwr_state, 0) = 0;
    return ((sem_fn)SLOT(r_osi_funcs_p, 56))(g_waking_sleeping_sem);
}
