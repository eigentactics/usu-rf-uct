/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/beacon_offset.h"

extern void empty_func_p_void_r_void(void);
extern void empty_func_p_u32_r_void(uint32_t);
extern uint8_t empty_func_p_void_r_bool(void);
extern void empty_func_p_pconfg_r_void(void *);
extern void empty_func_p_u8_r_void(uint8_t);
extern float empty_func_p_void_r_float(void);
extern void empty_func_p_ptsf_u32_r_void(uint64_t *, uint32_t);
extern void empty_func_p_u8_u8_pu16_pfloat_r_void(uint8_t, uint8_t, uint16_t *, float *);
extern void empty_func_p_u8_u8_float_float_pparams_r_void(uint8_t, uint8_t, float, float,
                                                          struct pm_beacon_offset_params *);
extern void empty_func_p_pvoid_r_void(void *);

/* Retail stores the slots in this order. */
void pm_beacon_offset_funcs_empty_init(void)
{
    struct pm_beacon_offset_funcs *table = ptr_beacon_offset_funcs;

    table->is_sampling = empty_func_p_void_r_bool;
    table->is_enabled = empty_func_p_void_r_bool;
    table->configure = empty_func_p_pconfg_r_void;
    table->resample_timeout_process = empty_func_p_pvoid_r_void;
    table->sample_start = empty_func_p_void_r_void;
    table->reset = empty_func_p_void_r_void;
    table->set_rx_beacon_standard = empty_func_p_u8_r_void;
    table->add_total_counter = empty_func_p_void_r_void;
    table->add_loss_counter = empty_func_p_void_r_void;
    table->init = empty_func_p_void_r_void;
    table->deinit = empty_func_p_void_r_void;
    table->get_rx_beacon_success_rate = empty_func_p_void_r_float;
    table->get_average = empty_func_p_u8_u8_pu16_pfloat_r_void;
    table->sample = empty_func_p_u32_r_void;
    table->check = empty_func_p_ptsf_u32_r_void;
    table->get_expect = empty_func_p_u8_u8_float_float_pparams_r_void;
    table->get_params = empty_func_p_u32_r_void;
}
