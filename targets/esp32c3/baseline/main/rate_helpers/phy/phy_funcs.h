/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * ESP32-C3 PHY ROM function table (g_phyFuns).
 *
 * phy_get_romfunc_addr() sets g_phyFuns = phy_get_romfuncs() (the ROM table)
 * and then stores RAM or newer-ROM implementations into fixed slots; each
 * such slot is named after the role of the function stored there
 * (phy_get_romfunc_addr.c, retail phy_init.o).  The prototypes of those
 * functions are not pinned here.
 *
 * The four analog-register (regi2c) slots follow ESP-IDF
 * components/esp_rom/include/esp_rom_regi2c.h: libphy calls them with
 * (block, host_id, reg_add[, msb, lsb][, data]) where the block ids match
 * soc/esp32c3 regi2c_*.h (0x66 I2C_BBPLL, 0x6d I2C_DIG_REG, 0x61 I2C_ULP, ...)
 * and phy_i2c_check() reads each block through slot 428 (i2c_read).
 *
 * Every slot is named after the function the ESP32-C3 ROM puts there:
 * g_phyFuns_instance (0x3fcdf300, 0x2b8 bytes, .data_phyrom) in ESP-IDF's
 * esp-rom-elfs esp32c3_rev3_rom.elf, whose initial words are the ROM
 * routines listed next to each slot (name = ROM symbol without "rom_").
 * phy_get_romfunc_addr() replaces 39 of them (11 only when
 * phy_rom_version_byte is 0, 5 only when it is not, 23 always); four of those (0x030, 0x130, 0x138, 0x210)
 * are repurposed for RAM helpers and keep the name of what libphy stores.
 * The rev0 ROM's smaller table (0x234 bytes) is reached only through the
 * version-0 patches.
 */
#ifndef PHY_PHY_FUNCS_H
#define PHY_PHY_FUNCS_H

#include <stddef.h>
#include <stdint.h>

/*
 * Every entry is stored as phy_func_t and cast at the call site: libphy call
 * sites forward or drop the a0 result differently (a tail call that returns
 * whatever the ROM routine left in a0 needs a non-void type), and GCC accepts
 * a cast from void (*)(void) to any function type.
 */
typedef void (*phy_func_t)(void);

/* ESP-IDF esp_rom_regi2c.h prototypes for the four regi2c slots. */
typedef uint8_t (*phy_regi2c_read_fn)(uint8_t block, uint8_t host_id, uint8_t reg_add);
typedef uint8_t (*phy_regi2c_read_mask_fn)(uint8_t block, uint8_t host_id, uint8_t reg_add,
                                        uint8_t msb, uint8_t lsb);
typedef void (*phy_regi2c_write_fn)(uint8_t block, uint8_t host_id, uint8_t reg_add,
                                 uint8_t data);
typedef void (*phy_regi2c_write_mask_fn)(uint8_t block, uint8_t host_id, uint8_t reg_add,
                                      uint8_t msb, uint8_t lsb, uint8_t data);

struct phy_funcs {
    phy_func_t disable_agc;                 /* 0x000 rom_disable_agc */
    phy_func_t enable_agc;                  /* 0x004 rom_enable_agc */
    phy_func_t disable_wifi_agc;            /* 0x008 ROM rom_disable_wifi_agc; phy_get_romfunc_addr stores rom1_disable_wifi_agc */
    phy_func_t enable_wifi_agc;             /* 0x00c ROM rom_enable_wifi_agc; phy_get_romfunc_addr stores rom1_enable_wifi_agc */
    phy_func_t phy_disable_cca;             /* 0x010 rom_phy_disable_cca */
    phy_func_t phy_enable_cca;              /* 0x014 rom_phy_enable_cca */
    phy_func_t pow_usr;                     /* 0x018 rom_pow_usr */
    phy_func_t set_loopback_gain;           /* 0x01c rom_set_loopback_gain */
    phy_func_t set_cal_rxdc;                /* 0x020 rom_set_cal_rxdc */
    phy_func_t loopback_mode_en;            /* 0x024 rom_loopback_mode_en */
    phy_func_t get_data_sat;                /* 0x028 rom_get_data_sat */
    phy_func_t write_gain_mem;              /* 0x02c rom_write_gain_mem */
    phy_func_t i2c_exit_critical;           /* 0x030 ROM rom_set_tx_gain_table; phy_get_romfunc_addr stores phy_i2c_exit_critical */
    phy_func_t bt_index_to_bb;              /* 0x034 rom_bt_index_to_bb */
    phy_func_t bt_bb_to_index;              /* 0x038 rom_bt_bb_to_index */
    phy_func_t get_bbgain_db;               /* 0x03c rom_get_bbgain_db */
    phy_func_t wr_bt_tx_atten;              /* 0x040 rom_wr_bt_tx_atten */
    phy_func_t wr_bt_tx_gain_mem;           /* 0x044 rom_wr_bt_tx_gain_mem */
    phy_func_t set_tx_dig_gain;             /* 0x048 rom_set_tx_dig_gain; patched by phy_get_romfunc_addr */
    phy_func_t rx_gain_force;               /* 0x04c rom_rx_gain_force */
    phy_func_t set_txclk_en;                /* 0x050 rom_set_txclk_en */
    phy_func_t set_rxclk_en;                /* 0x054 rom_set_rxclk_en */
    phy_func_t spur_reg_write_one_tone;     /* 0x058 rom_spur_reg_write_one_tone */
    phy_func_t spur_cal;                    /* 0x05c rom_spur_cal */
    phy_func_t spur_coef_cfg;               /* 0x060 rom_spur_coef_cfg */
    phy_func_t bb_wdg_test_en;              /* 0x064 rom_bb_wdg_test_en */
    phy_func_t mhz2ieee;                    /* 0x068 rom_mhz2ieee */
    phy_func_t bb_bss_cbw40_dig;            /* 0x06c rom_bb_bss_cbw40_dig */
    phy_func_t cbw2040_cfg;                 /* 0x070 rom_cbw2040_cfg */
    phy_func_t mac_tx_chan_offset;          /* 0x074 rom_mac_tx_chan_offset */
    phy_func_t bb_bss_cbw40;                /* 0x078 rom_bb_bss_cbw40 */
    phy_func_t noise_floor_auto_set;        /* 0x07c rom_noise_floor_auto_set */
    phy_func_t phy_get_noisefloor;          /* 0x080 rom_phy_get_noisefloor */
    phy_func_t check_noise_floor;           /* 0x084 rom_check_noise_floor */
    phy_func_t read_hw_noisefloor;          /* 0x088 rom_read_hw_noisefloor */
    phy_func_t set_noise_floor;             /* 0x08c ROM rom_set_noise_floor; phy_get_romfunc_addr stores rom1_set_noise_floor */
    phy_func_t set_cca;                     /* 0x090 rom_set_cca */
    phy_func_t bb_wdt_rst_enable;           /* 0x094 rom_bb_wdt_rst_enable */
    phy_func_t bb_wdt_int_enable;           /* 0x098 rom_bb_wdt_int_enable */
    phy_func_t bb_wdt_timeout_clear;        /* 0x09c rom_bb_wdt_timeout_clear */
    phy_func_t bb_wdt_get_status;           /* 0x0a0 rom_bb_wdt_get_status */
    phy_func_t phy_byte_to_word;            /* 0x0a4 rom_phy_byte_to_word */
    phy_func_t tx_paon_set;                 /* 0x0a8 ROM rom_tx_paon_set; phy_get_romfunc_addr stores rom1_tx_paon_set */
    phy_func_t i2cmst_reg_init;             /* 0x0ac rom_i2cmst_reg_init */
    phy_func_t iq_corr_enable;              /* 0x0b0 rom_iq_corr_enable */
    phy_func_t fe_reg_init;                 /* 0x0b4 rom_fe_reg_init */
    phy_func_t agc_reg_init;                /* 0x0b8 rom_agc_reg_init; patched by phy_get_romfunc_addr */
    phy_func_t bb_reg_init;                 /* 0x0bc rom_bb_reg_init; patched by phy_get_romfunc_addr */
    phy_func_t mac_enable_bb;               /* 0x0c0 rom_mac_enable_bb */
    phy_func_t bb_wdg_cfg;                  /* 0x0c4 rom_bb_wdg_cfg */
    phy_func_t force_txon;                  /* 0x0c8 rom_force_txon */
    phy_func_t fe_txrx_reset;               /* 0x0cc rom_fe_txrx_reset */
    phy_func_t set_rx_comp;                 /* 0x0d0 rom_set_rx_comp */
    phy_func_t set_pbus_reg;                /* 0x0d4 ROM rom_set_pbus_reg; phy_get_romfunc_addr stores ram1_set_pbus_reg */
    phy_func_t write_chan_freq;             /* 0x0d8 rom_write_chan_freq */
    phy_func_t phy_get_rx_freq;             /* 0x0dc rom_phy_get_rx_freq */
    phy_func_t phy_xpd_rf;                  /* 0x0e0 rom_phy_xpd_rf; patched by phy_get_romfunc_addr */
    phy_func_t set_xpd_sar;                 /* 0x0e4 rom_set_xpd_sar */
    phy_func_t write_dac_gain2;             /* 0x0e8 rom_write_dac_gain2 */
    phy_func_t txbbgain_to_index;           /* 0x0ec rom_txbbgain_to_index; patched by phy_get_romfunc_addr */
    phy_func_t index_to_txbbgain;           /* 0x0f0 rom_index_to_txbbgain; patched by phy_get_romfunc_addr */
    phy_func_t rtc_sar2_init;               /* 0x0f4 rom_rtc_sar2_init */
    phy_func_t pwdet_sar2_init;             /* 0x0f8 rom_pwdet_sar2_init */
    phy_func_t en_pwdet;                    /* 0x0fc rom_en_pwdet */
    phy_func_t abs_temp;                    /* 0x100 rom_abs_temp */
    phy_func_t iq_est_enable;               /* 0x104 ROM rom_iq_est_enable; phy_get_romfunc_addr stores ram_iq_est_enable */
    phy_func_t iq_est_disable;              /* 0x108 rom_iq_est_disable */
    phy_func_t dc_iq_est;                   /* 0x10c rom_dc_iq_est */
    phy_func_t set_chan_cal_interp;         /* 0x110 rom_set_chan_cal_interp */
    phy_func_t set_txcap_reg;               /* 0x114 rom_set_txcap_reg; patched by phy_get_romfunc_addr */
    phy_func_t linear_to_db;                /* 0x118 rom_linear_to_db */
    phy_func_t wifi_11g_rate_chg;           /* 0x11c rom_wifi_11g_rate_chg */
    phy_func_t get_target_power_offset;     /* 0x120 rom_get_target_power_offset */
    phy_func_t write_txrate_power_offset;   /* 0x124 rom_write_txrate_power_offset; patched by phy_get_romfunc_addr */
    phy_func_t get_rate_fcc_index;          /* 0x128 ROM rom_get_rate_fcc_index; phy_get_romfunc_addr stores rom1_get_rate_fcc_index */
    phy_func_t get_rate_target_power;       /* 0x12c rom_get_rate_target_power */
    phy_func_t set_tsens_power;             /* 0x130 ROM rom_write_wifi_dig_gain; phy_get_romfunc_addr stores phy_set_tsens_power */
    phy_func_t target_power_add_backoff;    /* 0x134 rom_target_power_add_backoff */
    phy_func_t i2c_enter_critical;          /* 0x138 ROM rom_get_rf_gain_qdb; phy_get_romfunc_addr stores phy_i2c_enter_critical */
    phy_func_t correct_rf_ana_gain;         /* 0x13c rom_correct_rf_ana_gain */
    phy_func_t bt_correct_rf_ana_gain;      /* 0x140 rom_bt_correct_rf_ana_gain */
    phy_func_t pkdet_vol_start;             /* 0x144 ROM rom_pkdet_vol_start; phy_get_romfunc_addr stores ram_pkdet_vol_start */
    phy_func_t read_sar_dout;               /* 0x148 rom_read_sar_dout */
    phy_func_t read_sar2_code;              /* 0x14c ROM rom_read_sar2_code; phy_get_romfunc_addr stores rom1_read_sar2_code */
    phy_func_t get_sar2_vol;                /* 0x150 rom_get_sar2_vol */
    phy_func_t get_pll_vol;                 /* 0x154 rom_get_pll_vol */
    phy_func_t phy_set_bbfreq_init;         /* 0x158 rom_phy_set_bbfreq_init */
    phy_func_t get_pwctrl_correct;          /* 0x15c rom_get_pwctrl_correct */
    phy_func_t tx_pwctrl_bg_init;           /* 0x160 rom_tx_pwctrl_bg_init */
    phy_func_t get_phy_target_power;        /* 0x164 rom_get_phy_target_power */
    phy_func_t temp_to_power;               /* 0x168 rom_temp_to_power */
    phy_func_t phy_track_pll_cap;           /* 0x16c rom_phy_track_pll_cap */
    phy_func_t phy_pwdet_always_en;         /* 0x170 rom_phy_pwdet_always_en */
    phy_func_t phy_pwdet_onetime_en;        /* 0x174 rom_phy_pwdet_onetime_en */
    phy_func_t get_i2c_read_mask;           /* 0x178 rom_get_i2c_read_mask */
    phy_func_t get_i2c_mst0_mask;           /* 0x17c rom_get_i2c_mst0_mask */
    phy_func_t get_i2c_hostid;              /* 0x180 ROM rom_get_i2c_hostid; phy_get_romfunc_addr stores rom1_get_i2c_hostid */
    phy_func_t enter_critical_phy;          /* 0x184 rom_enter_critical_phy */
    phy_func_t exit_critical_phy;           /* 0x188 rom_exit_critical_phy */
    phy_func_t chip_i2c_readReg_org;        /* 0x18c rom_chip_i2c_readReg_org */
    phy_func_t chip_i2c_readReg;            /* 0x190 ROM rom_chip_i2c_readReg; phy_get_romfunc_addr stores rom1_chip_i2c_readReg */
    phy_func_t i2c_paral_set_mst0;          /* 0x194 rom_i2c_paral_set_mst0 */
    phy_func_t i2c_paral_set_read;          /* 0x198 rom_i2c_paral_set_read */
    phy_func_t i2c_paral_read;              /* 0x19c rom_i2c_paral_read */
    phy_func_t i2c_paral_write;             /* 0x1a0 rom_i2c_paral_write */
    phy_func_t i2c_paral_write_num;         /* 0x1a4 rom_i2c_paral_write_num */
    phy_func_t i2c_paral_write_mask;        /* 0x1a8 rom_i2c_paral_write_mask */
    phy_func_t i2c_read;                    /* 0x1ac ROM rom_i2c_readReg; phy_regi2c_read_fn, esp_rom_regi2c.h */
    phy_func_t chip_i2c_writeReg;           /* 0x1b0 ROM rom_chip_i2c_writeReg; phy_get_romfunc_addr stores rom1_chip_i2c_writeReg */
    phy_func_t i2c_write;                   /* 0x1b4 ROM rom_i2c_writeReg; phy_regi2c_write_fn, esp_rom_regi2c.h */
    phy_func_t i2c_read_mask;               /* 0x1b8 ROM rom_i2c_readReg_Mask; phy_regi2c_read_mask_fn, esp_rom_regi2c.h */
    phy_func_t i2c_write_mask;              /* 0x1bc ROM rom_i2c_writeReg_Mask; phy_regi2c_write_mask_fn, esp_rom_regi2c.h */
    phy_func_t pbus_force_mode;             /* 0x1c0 ROM rom_pbus_force_mode; phy_get_romfunc_addr stores ram_pbus_force_mode */
    phy_func_t pbus_rd_addr;                /* 0x1c4 rom_pbus_rd_addr */
    phy_func_t pbus_rd_shift;               /* 0x1c8 rom_pbus_rd_shift */
    phy_func_t pbus_force_test;             /* 0x1cc rom_pbus_force_test */
    phy_func_t pbus_rd;                     /* 0x1d0 rom_pbus_rd */
    phy_func_t pbus_debugmode;              /* 0x1d4 rom_pbus_debugmode */
    phy_func_t pbus_workmode;               /* 0x1d8 rom_pbus_workmode */
    phy_func_t pbus_set_rxgain;             /* 0x1dc rom_pbus_set_rxgain */
    phy_func_t pbus_xpd_rx_off;             /* 0x1e0 rom_pbus_xpd_rx_off */
    phy_func_t pbus_xpd_rx_on;              /* 0x1e4 rom_pbus_xpd_rx_on */
    phy_func_t pbus_xpd_tx_off;             /* 0x1e8 rom_pbus_xpd_tx_off */
    phy_func_t pbus_xpd_tx_on;              /* 0x1ec rom_pbus_xpd_tx_on; patched by phy_get_romfunc_addr */
    phy_func_t pbus_set_dco;                /* 0x1f0 rom_pbus_set_dco */
    phy_func_t bb_bss_cbw40_ana;            /* 0x1f4 rom_bb_bss_cbw40_ana */
    phy_func_t chan_to_freq;                /* 0x1f8 rom_chan_to_freq */
    phy_func_t open_i2c_xpd;                /* 0x1fc rom_open_i2c_xpd; patched by phy_get_romfunc_addr */
    phy_func_t dac_rate_set;                /* 0x200 rom_dac_rate_set */
    phy_func_t tsens_read_init;             /* 0x204 rom_tsens_read_init */
    phy_func_t tsens_code_read;             /* 0x208 rom_tsens_code_read; patched by phy_get_romfunc_addr */
    phy_func_t tsens_index_to_dac;          /* 0x20c rom_tsens_index_to_dac */
    phy_func_t get_tsens_value;             /* 0x210 ROM rom_tsens_index_to_offset; phy_get_romfunc_addr stores phy_get_tsens_value */
    phy_func_t tsens_dac_cal;               /* 0x214 rom_tsens_dac_cal */
    phy_func_t code_to_temp;                /* 0x218 rom_code_to_temp */
    phy_func_t write_pll_cap_mem;           /* 0x21c rom_write_pll_cap_mem */
    phy_func_t pll_correct_dcap;            /* 0x220 rom_pll_correct_dcap */
    phy_func_t phy_en_hw_set_freq;          /* 0x224 ROM rom_phy_en_hw_set_freq; phy_get_romfunc_addr stores rom1_phy_en_hw_set_freq */
    phy_func_t phy_dis_hw_set_freq;         /* 0x228 ROM rom_phy_dis_hw_set_freq; phy_get_romfunc_addr stores ram1_phy_dis_hw_set_freq */
    phy_func_t pll_vol_cal;                 /* 0x22c rom_pll_vol_cal */
    phy_func_t wrtie_pll_cap;               /* 0x230 rom_wrtie_pll_cap */
    phy_func_t set_tx_gain_mem;             /* 0x234 rom_set_tx_gain_mem */
    phy_func_t bt_tx_dig_gain;              /* 0x238 rom_bt_tx_dig_gain */
    phy_func_t bt_get_tx_gain;              /* 0x23c ROM rom_bt_get_tx_gain; phy_get_romfunc_addr stores rom1_bt_get_tx_gain_new */
    phy_func_t get_chan_target_power;       /* 0x240 rom_get_chan_target_power */
    phy_func_t get_tx_gain_value;           /* 0x244 rom_get_tx_gain_value */
    phy_func_t wifi_tx_dig_gain;            /* 0x248 ROM rom_wifi_tx_dig_gain; phy_get_romfunc_addr stores rom1_wifi_tx_dig_gain */
    phy_func_t wifi_get_tx_gain;            /* 0x24c ROM rom_wifi_get_tx_gain; phy_get_romfunc_addr stores rom1_wifi_get_tx_gain */
    phy_func_t fe_i2c_reg_renew;            /* 0x250 ROM rom_fe_i2c_reg_renew; phy_get_romfunc_addr stores ram1_fe_i2c_reg_renew */
    phy_func_t wifi_agc_sat_gain;           /* 0x254 rom_wifi_agc_sat_gain */
    phy_func_t i2c_master_reset;            /* 0x258 ROM rom_i2c_master_reset; phy_get_romfunc_addr stores rom1_i2c_master_reset */
    phy_func_t bt_filter_reg;               /* 0x25c rom_bt_filter_reg */
    phy_func_t i2c_sar2_init_code;          /* 0x260 rom_i2c_sar2_init_code */
    phy_func_t phy_bbpll_cal;               /* 0x264 rom_phy_bbpll_cal */
    phy_func_t phy_param_addr;              /* 0x268 rom_phy_param_addr */
    phy_func_t phy_reg_init;                /* 0x26c rom_phy_reg_init */
    phy_func_t set_chan_reg;                /* 0x270 rom_set_chan_reg */
    phy_func_t phy_wakeup_init;             /* 0x274 rom_phy_wakeup_init */
    phy_func_t phy_i2c_init1;               /* 0x278 ROM rom_phy_i2c_init1; phy_get_romfunc_addr stores rom1_phy_i2c_init1 */
    phy_func_t tsens_temp_read;             /* 0x27c ROM rom_tsens_temp_read; phy_get_romfunc_addr stores rom1_tsens_temp_read */
    phy_func_t bt_track_pll_cap;            /* 0x280 rom_bt_track_pll_cap */
    phy_func_t wifi_track_pll_cap;          /* 0x284 rom_wifi_track_pll_cap */
    phy_func_t wifi_set_tx_gain;            /* 0x288 ROM rom_wifi_set_tx_gain; phy_get_romfunc_addr stores ram1_wifi_set_tx_gain */
    phy_func_t txpwr_cal_track;             /* 0x28c ROM rom_txpwr_cal_track; phy_get_romfunc_addr stores rom1_txpwr_cal_track */
    phy_func_t tx_pwctrl_background;        /* 0x290 rom_tx_pwctrl_background */
    phy_func_t bt_set_tx_gain;              /* 0x294 rom_bt_set_tx_gain */
    phy_func_t noise_check_loop;            /* 0x298 rom_noise_check_loop */
    phy_func_t phy_close_rf;                /* 0x29c rom_phy_close_rf */
    phy_func_t phy_xpd_tsens;               /* 0x2a0 rom_phy_xpd_tsens */
    phy_func_t phy_freq_mem_backup;         /* 0x2a4 rom_phy_freq_mem_backup */
    phy_func_t phy_ant_init;                /* 0x2a8 rom_phy_ant_init */
    phy_func_t bt_track_tx_power;           /* 0x2ac rom_bt_track_tx_power */
    phy_func_t wifi_track_tx_power;         /* 0x2b0 rom_wifi_track_tx_power */
    phy_func_t phy_dig_reg_backup;          /* 0x2b4 rom_phy_dig_reg_backup */
};

_Static_assert(offsetof(struct phy_funcs, disable_agc) == 0x000, "disable_agc");
_Static_assert(offsetof(struct phy_funcs, enable_agc) == 0x004, "enable_agc");
_Static_assert(offsetof(struct phy_funcs, disable_wifi_agc) == 0x008, "disable_wifi_agc");
_Static_assert(offsetof(struct phy_funcs, enable_wifi_agc) == 0x00c, "enable_wifi_agc");
_Static_assert(offsetof(struct phy_funcs, phy_disable_cca) == 0x010, "phy_disable_cca");
_Static_assert(offsetof(struct phy_funcs, phy_enable_cca) == 0x014, "phy_enable_cca");
_Static_assert(offsetof(struct phy_funcs, pow_usr) == 0x018, "pow_usr");
_Static_assert(offsetof(struct phy_funcs, set_loopback_gain) == 0x01c, "set_loopback_gain");
_Static_assert(offsetof(struct phy_funcs, set_cal_rxdc) == 0x020, "set_cal_rxdc");
_Static_assert(offsetof(struct phy_funcs, loopback_mode_en) == 0x024, "loopback_mode_en");
_Static_assert(offsetof(struct phy_funcs, get_data_sat) == 0x028, "get_data_sat");
_Static_assert(offsetof(struct phy_funcs, write_gain_mem) == 0x02c, "write_gain_mem");
_Static_assert(offsetof(struct phy_funcs, i2c_exit_critical) == 0x030, "i2c_exit_critical");
_Static_assert(offsetof(struct phy_funcs, bt_index_to_bb) == 0x034, "bt_index_to_bb");
_Static_assert(offsetof(struct phy_funcs, bt_bb_to_index) == 0x038, "bt_bb_to_index");
_Static_assert(offsetof(struct phy_funcs, get_bbgain_db) == 0x03c, "get_bbgain_db");
_Static_assert(offsetof(struct phy_funcs, wr_bt_tx_atten) == 0x040, "wr_bt_tx_atten");
_Static_assert(offsetof(struct phy_funcs, wr_bt_tx_gain_mem) == 0x044, "wr_bt_tx_gain_mem");
_Static_assert(offsetof(struct phy_funcs, set_tx_dig_gain) == 0x048, "set_tx_dig_gain");
_Static_assert(offsetof(struct phy_funcs, rx_gain_force) == 0x04c, "rx_gain_force");
_Static_assert(offsetof(struct phy_funcs, set_txclk_en) == 0x050, "set_txclk_en");
_Static_assert(offsetof(struct phy_funcs, set_rxclk_en) == 0x054, "set_rxclk_en");
_Static_assert(offsetof(struct phy_funcs, spur_reg_write_one_tone) == 0x058, "spur_reg_write_one_tone");
_Static_assert(offsetof(struct phy_funcs, spur_cal) == 0x05c, "spur_cal");
_Static_assert(offsetof(struct phy_funcs, spur_coef_cfg) == 0x060, "spur_coef_cfg");
_Static_assert(offsetof(struct phy_funcs, bb_wdg_test_en) == 0x064, "bb_wdg_test_en");
_Static_assert(offsetof(struct phy_funcs, mhz2ieee) == 0x068, "mhz2ieee");
_Static_assert(offsetof(struct phy_funcs, bb_bss_cbw40_dig) == 0x06c, "bb_bss_cbw40_dig");
_Static_assert(offsetof(struct phy_funcs, cbw2040_cfg) == 0x070, "cbw2040_cfg");
_Static_assert(offsetof(struct phy_funcs, mac_tx_chan_offset) == 0x074, "mac_tx_chan_offset");
_Static_assert(offsetof(struct phy_funcs, bb_bss_cbw40) == 0x078, "bb_bss_cbw40");
_Static_assert(offsetof(struct phy_funcs, noise_floor_auto_set) == 0x07c, "noise_floor_auto_set");
_Static_assert(offsetof(struct phy_funcs, phy_get_noisefloor) == 0x080, "phy_get_noisefloor");
_Static_assert(offsetof(struct phy_funcs, check_noise_floor) == 0x084, "check_noise_floor");
_Static_assert(offsetof(struct phy_funcs, read_hw_noisefloor) == 0x088, "read_hw_noisefloor");
_Static_assert(offsetof(struct phy_funcs, set_noise_floor) == 0x08c, "set_noise_floor");
_Static_assert(offsetof(struct phy_funcs, set_cca) == 0x090, "set_cca");
_Static_assert(offsetof(struct phy_funcs, bb_wdt_rst_enable) == 0x094, "bb_wdt_rst_enable");
_Static_assert(offsetof(struct phy_funcs, bb_wdt_int_enable) == 0x098, "bb_wdt_int_enable");
_Static_assert(offsetof(struct phy_funcs, bb_wdt_timeout_clear) == 0x09c, "bb_wdt_timeout_clear");
_Static_assert(offsetof(struct phy_funcs, bb_wdt_get_status) == 0x0a0, "bb_wdt_get_status");
_Static_assert(offsetof(struct phy_funcs, phy_byte_to_word) == 0x0a4, "phy_byte_to_word");
_Static_assert(offsetof(struct phy_funcs, tx_paon_set) == 0x0a8, "tx_paon_set");
_Static_assert(offsetof(struct phy_funcs, i2cmst_reg_init) == 0x0ac, "i2cmst_reg_init");
_Static_assert(offsetof(struct phy_funcs, iq_corr_enable) == 0x0b0, "iq_corr_enable");
_Static_assert(offsetof(struct phy_funcs, fe_reg_init) == 0x0b4, "fe_reg_init");
_Static_assert(offsetof(struct phy_funcs, agc_reg_init) == 0x0b8, "agc_reg_init");
_Static_assert(offsetof(struct phy_funcs, bb_reg_init) == 0x0bc, "bb_reg_init");
_Static_assert(offsetof(struct phy_funcs, mac_enable_bb) == 0x0c0, "mac_enable_bb");
_Static_assert(offsetof(struct phy_funcs, bb_wdg_cfg) == 0x0c4, "bb_wdg_cfg");
_Static_assert(offsetof(struct phy_funcs, force_txon) == 0x0c8, "force_txon");
_Static_assert(offsetof(struct phy_funcs, fe_txrx_reset) == 0x0cc, "fe_txrx_reset");
_Static_assert(offsetof(struct phy_funcs, set_rx_comp) == 0x0d0, "set_rx_comp");
_Static_assert(offsetof(struct phy_funcs, set_pbus_reg) == 0x0d4, "set_pbus_reg");
_Static_assert(offsetof(struct phy_funcs, write_chan_freq) == 0x0d8, "write_chan_freq");
_Static_assert(offsetof(struct phy_funcs, phy_get_rx_freq) == 0x0dc, "phy_get_rx_freq");
_Static_assert(offsetof(struct phy_funcs, phy_xpd_rf) == 0x0e0, "phy_xpd_rf");
_Static_assert(offsetof(struct phy_funcs, set_xpd_sar) == 0x0e4, "set_xpd_sar");
_Static_assert(offsetof(struct phy_funcs, write_dac_gain2) == 0x0e8, "write_dac_gain2");
_Static_assert(offsetof(struct phy_funcs, txbbgain_to_index) == 0x0ec, "txbbgain_to_index");
_Static_assert(offsetof(struct phy_funcs, index_to_txbbgain) == 0x0f0, "index_to_txbbgain");
_Static_assert(offsetof(struct phy_funcs, rtc_sar2_init) == 0x0f4, "rtc_sar2_init");
_Static_assert(offsetof(struct phy_funcs, pwdet_sar2_init) == 0x0f8, "pwdet_sar2_init");
_Static_assert(offsetof(struct phy_funcs, en_pwdet) == 0x0fc, "en_pwdet");
_Static_assert(offsetof(struct phy_funcs, abs_temp) == 0x100, "abs_temp");
_Static_assert(offsetof(struct phy_funcs, iq_est_enable) == 0x104, "iq_est_enable");
_Static_assert(offsetof(struct phy_funcs, iq_est_disable) == 0x108, "iq_est_disable");
_Static_assert(offsetof(struct phy_funcs, dc_iq_est) == 0x10c, "dc_iq_est");
_Static_assert(offsetof(struct phy_funcs, set_chan_cal_interp) == 0x110, "set_chan_cal_interp");
_Static_assert(offsetof(struct phy_funcs, set_txcap_reg) == 0x114, "set_txcap_reg");
_Static_assert(offsetof(struct phy_funcs, linear_to_db) == 0x118, "linear_to_db");
_Static_assert(offsetof(struct phy_funcs, wifi_11g_rate_chg) == 0x11c, "wifi_11g_rate_chg");
_Static_assert(offsetof(struct phy_funcs, get_target_power_offset) == 0x120, "get_target_power_offset");
_Static_assert(offsetof(struct phy_funcs, write_txrate_power_offset) == 0x124, "write_txrate_power_offset");
_Static_assert(offsetof(struct phy_funcs, get_rate_fcc_index) == 0x128, "get_rate_fcc_index");
_Static_assert(offsetof(struct phy_funcs, get_rate_target_power) == 0x12c, "get_rate_target_power");
_Static_assert(offsetof(struct phy_funcs, set_tsens_power) == 0x130, "set_tsens_power");
_Static_assert(offsetof(struct phy_funcs, target_power_add_backoff) == 0x134, "target_power_add_backoff");
_Static_assert(offsetof(struct phy_funcs, i2c_enter_critical) == 0x138, "i2c_enter_critical");
_Static_assert(offsetof(struct phy_funcs, correct_rf_ana_gain) == 0x13c, "correct_rf_ana_gain");
_Static_assert(offsetof(struct phy_funcs, bt_correct_rf_ana_gain) == 0x140, "bt_correct_rf_ana_gain");
_Static_assert(offsetof(struct phy_funcs, pkdet_vol_start) == 0x144, "pkdet_vol_start");
_Static_assert(offsetof(struct phy_funcs, read_sar_dout) == 0x148, "read_sar_dout");
_Static_assert(offsetof(struct phy_funcs, read_sar2_code) == 0x14c, "read_sar2_code");
_Static_assert(offsetof(struct phy_funcs, get_sar2_vol) == 0x150, "get_sar2_vol");
_Static_assert(offsetof(struct phy_funcs, get_pll_vol) == 0x154, "get_pll_vol");
_Static_assert(offsetof(struct phy_funcs, phy_set_bbfreq_init) == 0x158, "phy_set_bbfreq_init");
_Static_assert(offsetof(struct phy_funcs, get_pwctrl_correct) == 0x15c, "get_pwctrl_correct");
_Static_assert(offsetof(struct phy_funcs, tx_pwctrl_bg_init) == 0x160, "tx_pwctrl_bg_init");
_Static_assert(offsetof(struct phy_funcs, get_phy_target_power) == 0x164, "get_phy_target_power");
_Static_assert(offsetof(struct phy_funcs, temp_to_power) == 0x168, "temp_to_power");
_Static_assert(offsetof(struct phy_funcs, phy_track_pll_cap) == 0x16c, "phy_track_pll_cap");
_Static_assert(offsetof(struct phy_funcs, phy_pwdet_always_en) == 0x170, "phy_pwdet_always_en");
_Static_assert(offsetof(struct phy_funcs, phy_pwdet_onetime_en) == 0x174, "phy_pwdet_onetime_en");
_Static_assert(offsetof(struct phy_funcs, get_i2c_read_mask) == 0x178, "get_i2c_read_mask");
_Static_assert(offsetof(struct phy_funcs, get_i2c_mst0_mask) == 0x17c, "get_i2c_mst0_mask");
_Static_assert(offsetof(struct phy_funcs, get_i2c_hostid) == 0x180, "get_i2c_hostid");
_Static_assert(offsetof(struct phy_funcs, enter_critical_phy) == 0x184, "enter_critical_phy");
_Static_assert(offsetof(struct phy_funcs, exit_critical_phy) == 0x188, "exit_critical_phy");
_Static_assert(offsetof(struct phy_funcs, chip_i2c_readReg_org) == 0x18c, "chip_i2c_readReg_org");
_Static_assert(offsetof(struct phy_funcs, chip_i2c_readReg) == 0x190, "chip_i2c_readReg");
_Static_assert(offsetof(struct phy_funcs, i2c_paral_set_mst0) == 0x194, "i2c_paral_set_mst0");
_Static_assert(offsetof(struct phy_funcs, i2c_paral_set_read) == 0x198, "i2c_paral_set_read");
_Static_assert(offsetof(struct phy_funcs, i2c_paral_read) == 0x19c, "i2c_paral_read");
_Static_assert(offsetof(struct phy_funcs, i2c_paral_write) == 0x1a0, "i2c_paral_write");
_Static_assert(offsetof(struct phy_funcs, i2c_paral_write_num) == 0x1a4, "i2c_paral_write_num");
_Static_assert(offsetof(struct phy_funcs, i2c_paral_write_mask) == 0x1a8, "i2c_paral_write_mask");
_Static_assert(offsetof(struct phy_funcs, i2c_read) == 0x1ac, "i2c_read");
_Static_assert(offsetof(struct phy_funcs, chip_i2c_writeReg) == 0x1b0, "chip_i2c_writeReg");
_Static_assert(offsetof(struct phy_funcs, i2c_write) == 0x1b4, "i2c_write");
_Static_assert(offsetof(struct phy_funcs, i2c_read_mask) == 0x1b8, "i2c_read_mask");
_Static_assert(offsetof(struct phy_funcs, i2c_write_mask) == 0x1bc, "i2c_write_mask");
_Static_assert(offsetof(struct phy_funcs, pbus_force_mode) == 0x1c0, "pbus_force_mode");
_Static_assert(offsetof(struct phy_funcs, pbus_rd_addr) == 0x1c4, "pbus_rd_addr");
_Static_assert(offsetof(struct phy_funcs, pbus_rd_shift) == 0x1c8, "pbus_rd_shift");
_Static_assert(offsetof(struct phy_funcs, pbus_force_test) == 0x1cc, "pbus_force_test");
_Static_assert(offsetof(struct phy_funcs, pbus_rd) == 0x1d0, "pbus_rd");
_Static_assert(offsetof(struct phy_funcs, pbus_debugmode) == 0x1d4, "pbus_debugmode");
_Static_assert(offsetof(struct phy_funcs, pbus_workmode) == 0x1d8, "pbus_workmode");
_Static_assert(offsetof(struct phy_funcs, pbus_set_rxgain) == 0x1dc, "pbus_set_rxgain");
_Static_assert(offsetof(struct phy_funcs, pbus_xpd_rx_off) == 0x1e0, "pbus_xpd_rx_off");
_Static_assert(offsetof(struct phy_funcs, pbus_xpd_rx_on) == 0x1e4, "pbus_xpd_rx_on");
_Static_assert(offsetof(struct phy_funcs, pbus_xpd_tx_off) == 0x1e8, "pbus_xpd_tx_off");
_Static_assert(offsetof(struct phy_funcs, pbus_xpd_tx_on) == 0x1ec, "pbus_xpd_tx_on");
_Static_assert(offsetof(struct phy_funcs, pbus_set_dco) == 0x1f0, "pbus_set_dco");
_Static_assert(offsetof(struct phy_funcs, bb_bss_cbw40_ana) == 0x1f4, "bb_bss_cbw40_ana");
_Static_assert(offsetof(struct phy_funcs, chan_to_freq) == 0x1f8, "chan_to_freq");
_Static_assert(offsetof(struct phy_funcs, open_i2c_xpd) == 0x1fc, "open_i2c_xpd");
_Static_assert(offsetof(struct phy_funcs, dac_rate_set) == 0x200, "dac_rate_set");
_Static_assert(offsetof(struct phy_funcs, tsens_read_init) == 0x204, "tsens_read_init");
_Static_assert(offsetof(struct phy_funcs, tsens_code_read) == 0x208, "tsens_code_read");
_Static_assert(offsetof(struct phy_funcs, tsens_index_to_dac) == 0x20c, "tsens_index_to_dac");
_Static_assert(offsetof(struct phy_funcs, get_tsens_value) == 0x210, "get_tsens_value");
_Static_assert(offsetof(struct phy_funcs, tsens_dac_cal) == 0x214, "tsens_dac_cal");
_Static_assert(offsetof(struct phy_funcs, code_to_temp) == 0x218, "code_to_temp");
_Static_assert(offsetof(struct phy_funcs, write_pll_cap_mem) == 0x21c, "write_pll_cap_mem");
_Static_assert(offsetof(struct phy_funcs, pll_correct_dcap) == 0x220, "pll_correct_dcap");
_Static_assert(offsetof(struct phy_funcs, phy_en_hw_set_freq) == 0x224, "phy_en_hw_set_freq");
_Static_assert(offsetof(struct phy_funcs, phy_dis_hw_set_freq) == 0x228, "phy_dis_hw_set_freq");
_Static_assert(offsetof(struct phy_funcs, pll_vol_cal) == 0x22c, "pll_vol_cal");
_Static_assert(offsetof(struct phy_funcs, wrtie_pll_cap) == 0x230, "wrtie_pll_cap");
_Static_assert(offsetof(struct phy_funcs, set_tx_gain_mem) == 0x234, "set_tx_gain_mem");
_Static_assert(offsetof(struct phy_funcs, bt_tx_dig_gain) == 0x238, "bt_tx_dig_gain");
_Static_assert(offsetof(struct phy_funcs, bt_get_tx_gain) == 0x23c, "bt_get_tx_gain");
_Static_assert(offsetof(struct phy_funcs, get_chan_target_power) == 0x240, "get_chan_target_power");
_Static_assert(offsetof(struct phy_funcs, get_tx_gain_value) == 0x244, "get_tx_gain_value");
_Static_assert(offsetof(struct phy_funcs, wifi_tx_dig_gain) == 0x248, "wifi_tx_dig_gain");
_Static_assert(offsetof(struct phy_funcs, wifi_get_tx_gain) == 0x24c, "wifi_get_tx_gain");
_Static_assert(offsetof(struct phy_funcs, fe_i2c_reg_renew) == 0x250, "fe_i2c_reg_renew");
_Static_assert(offsetof(struct phy_funcs, wifi_agc_sat_gain) == 0x254, "wifi_agc_sat_gain");
_Static_assert(offsetof(struct phy_funcs, i2c_master_reset) == 0x258, "i2c_master_reset");
_Static_assert(offsetof(struct phy_funcs, bt_filter_reg) == 0x25c, "bt_filter_reg");
_Static_assert(offsetof(struct phy_funcs, i2c_sar2_init_code) == 0x260, "i2c_sar2_init_code");
_Static_assert(offsetof(struct phy_funcs, phy_bbpll_cal) == 0x264, "phy_bbpll_cal");
_Static_assert(offsetof(struct phy_funcs, phy_param_addr) == 0x268, "phy_param_addr");
_Static_assert(offsetof(struct phy_funcs, phy_reg_init) == 0x26c, "phy_reg_init");
_Static_assert(offsetof(struct phy_funcs, set_chan_reg) == 0x270, "set_chan_reg");
_Static_assert(offsetof(struct phy_funcs, phy_wakeup_init) == 0x274, "phy_wakeup_init");
_Static_assert(offsetof(struct phy_funcs, phy_i2c_init1) == 0x278, "phy_i2c_init1");
_Static_assert(offsetof(struct phy_funcs, tsens_temp_read) == 0x27c, "tsens_temp_read");
_Static_assert(offsetof(struct phy_funcs, bt_track_pll_cap) == 0x280, "bt_track_pll_cap");
_Static_assert(offsetof(struct phy_funcs, wifi_track_pll_cap) == 0x284, "wifi_track_pll_cap");
_Static_assert(offsetof(struct phy_funcs, wifi_set_tx_gain) == 0x288, "wifi_set_tx_gain");
_Static_assert(offsetof(struct phy_funcs, txpwr_cal_track) == 0x28c, "txpwr_cal_track");
_Static_assert(offsetof(struct phy_funcs, tx_pwctrl_background) == 0x290, "tx_pwctrl_background");
_Static_assert(offsetof(struct phy_funcs, bt_set_tx_gain) == 0x294, "bt_set_tx_gain");
_Static_assert(offsetof(struct phy_funcs, noise_check_loop) == 0x298, "noise_check_loop");
_Static_assert(offsetof(struct phy_funcs, phy_close_rf) == 0x29c, "phy_close_rf");
_Static_assert(offsetof(struct phy_funcs, phy_xpd_tsens) == 0x2a0, "phy_xpd_tsens");
_Static_assert(offsetof(struct phy_funcs, phy_freq_mem_backup) == 0x2a4, "phy_freq_mem_backup");
_Static_assert(offsetof(struct phy_funcs, phy_ant_init) == 0x2a8, "phy_ant_init");
_Static_assert(offsetof(struct phy_funcs, bt_track_tx_power) == 0x2ac, "bt_track_tx_power");
_Static_assert(offsetof(struct phy_funcs, wifi_track_tx_power) == 0x2b0, "wifi_track_tx_power");
_Static_assert(offsetof(struct phy_funcs, phy_dig_reg_backup) == 0x2b4, "phy_dig_reg_backup");
_Static_assert(sizeof(struct phy_funcs) == 0x2b8, "g_phyFuns_instance size");

extern struct phy_funcs *g_phyFuns;

/*
 * PHY_FUN(table, slot) reads a slot as the untyped word it is in the ROM
 * table.  It names the same slot as table->slot, but a few -Os bodies are
 * scheduled differently when the load is typed as a struct member, so
 * those use this form to keep their retail instruction order.
 */
#define PHY_FUN(table, slot) \
    (((void *const *)(table))[offsetof(struct phy_funcs, slot) / sizeof(void *)])

/*
 * Shared prototypes.  phy_printf is ESP-IDF esp_phy/src/lib_printf.c's
 * int phy_printf(const char *format, ...); ets_delay_us is the ROM routine
 * of esp_rom esp32c3/rom/ets_sys.h.  A source whose call has to keep a0
 * from ets_delay_us declares its own uint32_t-returning alias instead.
 */
int phy_printf(const char *format, ...);
void ets_delay_us(uint32_t us);

#endif /* PHY_PHY_FUNCS_H */
