/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void *r_hli_funcs_p;

extern uint8_t rwip_rst_state[];
extern uint8_t rwip_rf[];
extern uint8_t btdm_pwr_state[];
extern void *g_waking_sleeping_sem;

extern void esp_vshci_init(uint8_t state);
extern void bb_int_init(uint8_t state);

typedef void (*void_fn)(void);
typedef void (*state_fn)(uint8_t);
typedef const uint8_t *(*config_fn)(void);
typedef uint32_t (*sem_fn)(void *);

typedef void_fn rf_slot_t __attribute__((__may_alias__));
typedef uint32_t word_t __attribute__((__may_alias__));

/* Each dispatch-table entry occupies four bytes on RV32 ILP32. */
#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))
#define STATE_CALL(table, offset) \
    (SLOT((table), (offset), state_fn)(rwip_rst_state[0]))

uint32_t r_rwip_reset(void)
{
    SLOT(r_osi_funcs_p, 20, void_fn)();
    STATE_CALL(r_modules_funcs_p, 616);
    esp_vshci_init(rwip_rst_state[0]);
    SLOT(r_modules_funcs_p, 304, void_fn)();

    const uint8_t *config = SLOT(r_plf_funcs_p, 240, config_fn)();
    if (config[32] != 0)
        STATE_CALL(r_modules_funcs_p, 888);

    STATE_CALL(r_ip_funcs_p, 1852);
    STATE_CALL(r_ip_funcs_p, 132);

    state_fn hli_reset = SLOT((void **)r_hli_funcs_p, 8, state_fn);
    if (hli_reset != 0)
        hli_reset(rwip_rst_state[0]);

    STATE_CALL(r_ip_funcs_p, 296);
    bb_int_init(rwip_rst_state[0]);
    STATE_CALL(r_modules_funcs_p, 816);
    STATE_CALL(r_ip_funcs_p, 1708);
    STATE_CALL(r_ip_funcs_p, 1732);
    STATE_CALL(r_ip_funcs_p, 1760);
    STATE_CALL(r_ip_funcs_p, 1796);
    STATE_CALL(r_ip_funcs_p, 1832);
    STATE_CALL(r_modules_funcs_p, 668);
    SLOT(r_modules_funcs_p, 648, state_fn)(1);

    if (rwip_rst_state[0] == 2)
        (*(const rf_slot_t *)rwip_rf)();

    rwip_rst_state[0] = 2;
    SLOT(r_osi_funcs_p, 24, void_fn)();
    *(volatile word_t *)btdm_pwr_state = 0;

    return SLOT(r_osi_funcs_p, 56, sem_fn)(g_waking_sleeping_sem);
}
