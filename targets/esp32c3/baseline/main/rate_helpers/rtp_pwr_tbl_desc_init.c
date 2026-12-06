/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern uint8_t cs_rf_pwr_tbl_chip[];
extern uint8_t cs_rf_pwr_tbl_fpga[];

uint32_t rtp_pwr_tbl_desc_init(void)
{
    typedef const uint8_t *(*get_config_fn)(void);
    typedef void *(*get_descriptor_fn)(void);

    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[60])();
    const uint8_t *table = config[14] == 1
        ? cs_rf_pwr_tbl_chip
        : cs_rf_pwr_tbl_fpga;
    void *descriptor = ((get_descriptor_fn)r_modules_funcs_p[240])();

    return (uint32_t)(uintptr_t)memcpy(descriptor, table, 12);
}
