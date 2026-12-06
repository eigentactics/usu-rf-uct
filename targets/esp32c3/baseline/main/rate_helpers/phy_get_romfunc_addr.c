/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "phy/phy_funcs.h"
#include "phy/phy_param.h"
extern void *phy_get_romfuncs(void);
extern uint32_t chip726_phyrom_version_num(void);

/* The original forwards the value left in a0 by this call. */
extern uint32_t rom_phy_param_addr(void *);

extern void rom_agc_reg_init(void);
extern void rom_bb_reg_init(void);
extern void rom_phy_xpd_rf(void);
extern void rom_set_txcap_reg(void);
extern void rom_write_txrate_power_offset(void);
extern void rom_pbus_xpd_tx_on(void);
extern void rom_open_i2c_xpd(void);
extern void rom_tsens_code_read(void);
extern void rom_set_tx_dig_gain(void);
extern void rom_txbbgain_to_index(void);
extern void rom_index_to_txbbgain(void);

extern void ram1_wifi_set_tx_gain(void);
extern void rom1_wifi_get_tx_gain(void);
extern void rom1_bt_get_tx_gain_new(void);
extern void rom1_txpwr_cal_track(void);
extern void rom1_wifi_tx_dig_gain(void);

extern void rom1_get_i2c_hostid(void);
extern void rom1_disable_wifi_agc(void);
extern void rom1_enable_wifi_agc(void);
extern void rom1_read_sar2_code(void);
extern void ram1_fe_i2c_reg_renew(void);
extern void ram1_phy_dis_hw_set_freq(void);
extern void rom1_phy_en_hw_set_freq(void);
extern void rom1_set_noise_floor(void);
extern void rom1_tx_paon_set(void);
extern void rom1_chip_i2c_writeReg(void);
extern void rom1_chip_i2c_readReg(void);
extern void rom1_phy_i2c_init1(void);
extern void rom1_i2c_master_reset(void);
extern void ram1_set_pbus_reg(void);
extern void rom1_tsens_temp_read(void);
extern void phy_get_tsens_value(void);
extern void phy_set_tsens_power(void);
extern void phy_i2c_enter_critical(void) __attribute__((weak));
extern void phy_i2c_exit_critical(void) __attribute__((weak));
extern void ram_pbus_force_mode(void);
extern void rom1_get_rate_fcc_index(void);
extern void ram_pkdet_vol_start(void);
extern void ram_iq_est_enable(void);

/* Byte at offset zero of .LANCHOR2. */
static volatile uint8_t phy_rom_version_byte;

typedef uint32_t table_word __attribute__((__may_alias__));

/* Store symbol into the named struct phy_funcs slot, as a table word. */
#define PATCH(slot, symbol) \
    (table[offsetof(struct phy_funcs, slot) / sizeof(table_word)] = \
     (uint32_t)(uintptr_t)&(symbol))

uint32_t phy_get_romfunc_addr(void)
{
    struct phy_funcs *volatile *const table_slot = &g_phyFuns;
    volatile table_word *table;
    uint32_t result;
    uint8_t version;

    *table_slot = phy_get_romfuncs();
    phy_rom_version_byte = (uint8_t)chip726_phyrom_version_num();
    result = rom_phy_param_addr(&phy_param);

    version = phy_rom_version_byte;
    table = (volatile table_word *)*table_slot;

    if (version == 0) {
        PATCH(agc_reg_init, rom_agc_reg_init);
        PATCH(bb_reg_init, rom_bb_reg_init);
        PATCH(phy_xpd_rf, rom_phy_xpd_rf);
        PATCH(set_txcap_reg, rom_set_txcap_reg);
        PATCH(write_txrate_power_offset, rom_write_txrate_power_offset);
        PATCH(pbus_xpd_tx_on, rom_pbus_xpd_tx_on);
        PATCH(open_i2c_xpd, rom_open_i2c_xpd);
        PATCH(tsens_code_read, rom_tsens_code_read);
        PATCH(set_tx_dig_gain, rom_set_tx_dig_gain);
        PATCH(txbbgain_to_index, rom_txbbgain_to_index);
        PATCH(index_to_txbbgain, rom_index_to_txbbgain);
    } else {
        PATCH(wifi_set_tx_gain, ram1_wifi_set_tx_gain);
        PATCH(wifi_get_tx_gain, rom1_wifi_get_tx_gain);
        PATCH(bt_get_tx_gain, rom1_bt_get_tx_gain_new);
        PATCH(txpwr_cal_track, rom1_txpwr_cal_track);
        PATCH(wifi_tx_dig_gain, rom1_wifi_tx_dig_gain);
    }

    table = (volatile table_word *)*table_slot;
    PATCH(get_i2c_hostid, rom1_get_i2c_hostid);
    PATCH(disable_wifi_agc, rom1_disable_wifi_agc);
    PATCH(enable_wifi_agc, rom1_enable_wifi_agc);
    PATCH(read_sar2_code, rom1_read_sar2_code);
    PATCH(fe_i2c_reg_renew, ram1_fe_i2c_reg_renew);
    PATCH(phy_dis_hw_set_freq, ram1_phy_dis_hw_set_freq);
    PATCH(phy_en_hw_set_freq, rom1_phy_en_hw_set_freq);
    PATCH(set_noise_floor, rom1_set_noise_floor);
    PATCH(tx_paon_set, rom1_tx_paon_set);
    PATCH(chip_i2c_writeReg, rom1_chip_i2c_writeReg);
    PATCH(chip_i2c_readReg, rom1_chip_i2c_readReg);
    PATCH(phy_i2c_init1, rom1_phy_i2c_init1);
    PATCH(i2c_master_reset, rom1_i2c_master_reset);
    PATCH(set_pbus_reg, ram1_set_pbus_reg);
    PATCH(tsens_temp_read, rom1_tsens_temp_read);
    PATCH(get_tsens_value, phy_get_tsens_value);
    PATCH(set_tsens_power, phy_set_tsens_power);
    PATCH(i2c_enter_critical, phy_i2c_enter_critical);
    PATCH(i2c_exit_critical, phy_i2c_exit_critical);
    PATCH(pbus_force_mode, ram_pbus_force_mode);
    PATCH(get_rate_fcc_index, rom1_get_rate_fcc_index);
    PATCH(pkdet_vol_start, ram_pkdet_vol_start);
    PATCH(iq_est_enable, ram_iq_est_enable);

    return result;
}

#undef PATCH
