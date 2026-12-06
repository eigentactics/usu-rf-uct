/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"

/*
 * RV32IMC, little-endian ILP32.
 *
 * The entry point consumes a0, a1, and a2 before its first call. The
 * supplied (void) prototype cannot express that calling convention.
 * Use the three-argument declaration below for C callers; the linker
 * symbol is still register_chipv7_phy.
 *
 * Callees that are local to phy_init.o must be made link-visible when
 * linking this as a separate translation unit.
 */

#include "phy/phy_param.h"

extern void phy_get_romfunc_addr(void);
extern void rom1_i2c_master_reset(void);
extern void register_chipv7_phy_init_param(const void *);
extern uint32_t phy_get_rf_cal_version(void);
extern uint32_t phy_rfcal_data_check(uint32_t, void *, const void *, uint32_t);
extern void rf_cal_data_recovery(void *);
extern uint32_t phy_rfcal_data_check_value(void *, void *, uint32_t);
extern void rf_init(void);
extern void bb_init(void);
extern void get_temp_init(uint32_t, uint32_t);
extern void rf_cal_data_backup(void *);
extern void chip_v7_set_chan_offset(uint32_t);
extern void rom_phy_bbpll_cal(uint32_t);

/* Keep this as an external memset call rather than a compiler builtin. */
extern void *phy_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t phy_word_t __attribute__((__may_alias__));
typedef void (*phy_rom_call0_t)(void);
typedef void (*phy_rom_call3_t)(uint32_t, uint32_t, uint32_t);

enum {
    PHY_REGISTERED = 229,
    PHY_CHANNEL_OFFSET = 286,
    PHY_CAL_FLAGS = 288
};

struct phy_default_init {
    uint8_t prefix[2];
    uint16_t tag;
    uint32_t words[3];
    uint8_t reserved[112];
};

_Static_assert(sizeof(struct phy_default_init) == 128, "init data size");

uint32_t register_chipv7_phy_entry(const void *, void *, uint32_t)
    __asm__("register_chipv7_phy");

uint32_t register_chipv7_phy_entry(const void *init_data, void *cal_data,
                                  uint32_t cal_mode)
{
    _Alignas(16) struct {
        uint8_t check_scratch[96];
        struct phy_default_init fallback;
    } local;
    phy_word_t *const cal_flags =
        (phy_word_t *)(void *)&phy_param.param_flag;
    uint32_t result = 0;
    uint32_t saved_flags;

    phy_memset(&local.fallback, 0, sizeof local.fallback);
    local.fallback.prefix[0] = 2;
    local.fallback.tag = UINT16_C(0x5252);
    local.fallback.words[0] = UINT32_C(0x484c4c50);
    local.fallback.words[1] = UINT32_C(0x4648484c);
    local.fallback.words[2] = UINT32_C(0x4446464a);

    phy_param.cal_mode = (uint8_t)cal_mode;
    phy_get_romfunc_addr();
    ((phy_rom_call0_t)g_phyFuns->phy_dis_hw_set_freq)();
    rom1_i2c_master_reset();

    if (PHY_PARAM_BYTES[PHY_REGISTERED] == 0) {
        register_chipv7_phy_init_param(init_data != NULL
                                       ? init_data : &local.fallback);

        if (PHY_PARAM_BYTES[PHY_REGISTERED] == 0) {
            uint32_t version = phy_get_rf_cal_version();
            result = phy_rfcal_data_check(1, cal_data, init_data, version);

            if (cal_mode == 1 && result == 0) {
                rf_cal_data_recovery(cal_data);
                *cal_flags &= UINT32_C(0xfffefddf);
            } else {
                if (cal_mode == 1) {
                    cal_mode = 2;
                } else if (result == 0) {
                    (void)phy_rfcal_data_check_value(cal_data,
                                                     local.check_scratch, 0);
                }
                *cal_flags = 0;
            }
        }
    }

    saved_flags = *cal_flags;
    rf_init();
    bb_init();
    get_temp_init(((saved_flags >> 5) ^ 1u) & 1u,
                  ((saved_flags >> 20) ^ 1u) & 1u);

    if (PHY_PARAM_BYTES[PHY_REGISTERED] == 0 && cal_mode != 1) {
        uint32_t version;

        if (result == 0) {
            result = phy_rfcal_data_check_value(cal_data,
                                                local.check_scratch, 1) != 0;
        }
        rf_cal_data_backup(cal_data);
        version = phy_get_rf_cal_version();
        (void)phy_rfcal_data_check(0, cal_data, init_data, version);
    }

    if (PHY_PARAM_BYTES[PHY_REGISTERED] == 0 &&
        PHY_PARAM_BYTES[PHY_CHANNEL_OFFSET] != 0) {
        chip_v7_set_chan_offset(0);
    }

    rom_phy_bbpll_cal(0);
    *(volatile uint32_t *)(uintptr_t)UINT32_C(0x6001cd0c) = 23;
    ((phy_rom_call3_t)g_phyFuns->i2c_read)(99, 1, 0);
    PHY_PARAM_BYTES[PHY_REGISTERED] = 1;
    ((phy_rom_call0_t)g_phyFuns->phy_en_hw_set_freq)();

    return result;
}
