/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/beacon_offset.h"

void pm_beacon_offset_funcs_init(void)
{
    volatile struct pm_beacon_offset_funcs *const table = ptr_beacon_offset_funcs;

    table->sample_start = pm_beacon_offset_sample_start;
    table->sample = pm_beacon_offset_sample;
    table->reset = pm_beacon_offset_reset;
    table->is_sampling = pm_beacon_offset_is_sampling;
    table->is_enabled = pm_beacon_offset_is_enabled;
    table->configure = pm_beacon_offset_configure;
    table->resample_timeout_process = pm_beacon_offset_resample_timeout_process;
    table->set_rx_beacon_standard = pm_beacon_offset_set_rx_beacon_standard;
    table->get_rx_beacon_success_rate = pm_beacon_offset_get_rx_beacon_success_rate;
    table->add_total_counter = pm_beacon_offset_add_total_counter;
    table->add_loss_counter = pm_beacon_offset_add_loss_counter;
    table->check = pm_beacon_offset_check;
    table->init = pm_beacon_offset_init;
    table->deinit = pm_beacon_offset_deinit;
    table->get_average = pm_beacon_offset_get_average;
    table->get_expect = pm_beacon_offset_get_expect;
    table->get_params = pm_beacon_offset_get_params;
}
