/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a phy_init.o .text.register_chipv7_phy. */
#include <stdint.h>
#include <string.h>

#define REG(a) (*(volatile uint32_t *)(a))

typedef struct esp_phy_init_data esp_phy_init_data_t;
typedef struct esp_phy_calibration_data esp_phy_calibration_data_t;
typedef int esp_phy_calibration_mode_t;

extern void **g_phyFuns;
extern uint32_t phy_param[];
#define PARAM ((uint8_t *)phy_param)
#define PARAM_FLAGS (phy_param[0x120 / 4])
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

typedef void (*void_fn)(void);
typedef void (*one_fn)(uint32_t);
typedef void (*three_fn)(uint32_t, uint32_t, uint32_t);

extern void get_chip_version(void);
extern void pwr_limit_force(uint8_t *limits);
extern void phy_get_romfunc_addr(void);
extern void register_chipv7_phy_init_param(const void *init_data);
extern uint32_t phy_get_rf_cal_version(void);
extern uint32_t phy_rfcal_data_check(uint32_t mode, void *cal_data, const void *init_data, uint32_t version);
extern void rf_cal_data_recovery(void *cal_data);
extern uint32_t phy_rfcal_data_check_value(void *cal_data, uint8_t *scratch, uint32_t mode);
extern void rf_init(void);
extern void bb_init(void);
extern void get_temp_init(uint32_t a, uint32_t b);
extern void rf_cal_data_backup(void *cal_data);
extern void chip_v7_set_chan_offset(uint32_t offset);

int register_chipv7_phy(const esp_phy_init_data_t *init_data, esp_phy_calibration_data_t *cal_data,
                        esp_phy_calibration_mode_t cal_mode)
{
    /* The retail frame: the default init data at sp+0, the check-value scratch at sp+128 and one
     * spill word at sp+224 (the saved calibration flags, then the constant 1).  Callees are handed
     * pointers into this frame, so the layout is kept. */
    struct {
        uint8_t init[128];
        uint8_t scratch[96];
        volatile uint32_t spill;
    } frame;
    uint8_t mode;
    int result = 0;
    uint32_t flags;

    memset(frame.init, 0, 128);
    frame.init[2] = 82;
    frame.init[3] = 82;
    frame.init[4] = 80;
    frame.init[7] = 72;
    frame.init[9] = 72;
    frame.init[10] = 72;
    frame.init[5] = 76;
    frame.init[6] = 76;
    frame.init[8] = 76;
    frame.init[11] = 70;
    frame.init[13] = 70;
    frame.init[14] = 70;
    frame.init[12] = 74;
    frame.init[15] = 68;
    get_chip_version();
    pwr_limit_force(frame.init);
    phy_get_romfunc_addr();
    mode = (uint8_t)cal_mode;
    SLOT(0x204, void_fn)();
    SLOT(0x234, void_fn)();

    if (PARAM[229] == 0) {
        register_chipv7_phy_init_param(init_data != 0 ? (const void *)init_data : (const void *)frame.init);
    }
    if (PARAM[229] == 0) {
        result = (int)phy_rfcal_data_check(1, cal_data, init_data, phy_get_rf_cal_version());
        if (mode == 1) {
            mode = result != 0 ? 2 : 1;
        }
        if (mode != 1 && result == 0) {
            phy_rfcal_data_check_value(cal_data, frame.scratch, 0);
            PARAM_FLAGS = 0;
        } else if (mode == 1) {
            rf_cal_data_recovery(cal_data);
            PARAM_FLAGS = PARAM_FLAGS & 0xfffefddf;
        } else {
            PARAM_FLAGS = 0;
        }
    }

    frame.spill = PARAM_FLAGS;
    rf_init();
    bb_init();
    flags = frame.spill;
    frame.spill = 1;
    get_temp_init(((flags >> 5) & 1) ^ 1, ((flags >> 20) & 1) ^ 1);

    if (PARAM[229] == 0 && mode != 1) {
        if (result == 0) {
            if (phy_rfcal_data_check_value(cal_data, frame.scratch, frame.spill) != 0) {
                result = (uint8_t)frame.spill;
            }
        }
        rf_cal_data_backup(cal_data);
        phy_rfcal_data_check(0, cal_data, init_data, phy_get_rf_cal_version());
    }

    if (PARAM[229] == 0 && PARAM[0x11e] != 0) {
        chip_v7_set_chan_offset(0);
    }
    SLOT(0x240, one_fn)(0);
    REG(0x6001cd0c) = 23;
    SLOT(0x188, three_fn)(99, 1, 0);
    PARAM[229] = 1;
    SLOT(0x200, void_fn)();
    return result;
}
