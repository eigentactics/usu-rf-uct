/*
 * libphy's PHY parameter and calibration image, the 844-byte phy_param.
 *
 * phy_rfcal_data_sub() copies phy_param byte for byte to and from
 * esp_phy_calibration_data_t (ESP-IDF esp_phy_init.h) offsets 12..855, and
 * phy_rfcal_data_check() keeps that image's checksum at offset 856, so this
 * is the RF calibration data ESP-IDF stores in NVS.  rf_cal_data_recovery()
 * restores offsets 288..531 (param_flag onward) and the two SAR codes from
 * the same image.
 *
 * A field is named only from ESP-IDF, a phy_printf() label that prints it,
 * a single-purpose libphy setter, or a copy to or from a documented
 * register; the evidence is next to each field.  Everything else is
 * reserved_<offset>.  The printed "%d" fields are signed bytes even where
 * they are declared uint8_t here, as the existing readers expect.
 */
#ifndef PHY_PHY_PARAM_H
#define PHY_PHY_PARAM_H

#include <stddef.h>
#include <stdint.h>

struct phy_param {
    uint8_t reserved_0[146];
    /* 0x092: phy_get_tsens_value() result (rom1_tsens_temp_read);
     * phy_cal_print "temp_code=%d" */
    int16_t temp_code;
    /* 0x094: temp_code at the last ram2_rfpll_cap_track() correction,
     * printed as the previous value in "temp=%d,%d,delta=%d" */
    int16_t pll_track_temp_code;
    uint8_t reserved_96[2];
    /* 0x098: phy_set_most_tpw() */
    uint8_t most_tpw;
    uint8_t reserved_99;
    /* 0x09a: target_power_backoff(value), the only writer; ram1_wifi_set_tx_gain
     * subtracts it from wifi_correct_power */
    uint8_t target_power_backoff;
    uint8_t reserved_9b[2];
    /* 0x09d: phy_bt_power_track() */
    uint8_t bt_power_track;
    uint8_t reserved_9e;
    /* 0x09f: I2C_ULP_OCODE as read at init, then the I2C_ULP_EXT_CODE in
     * force (rom2_ulp_ext_code_set); "ulp_code_init=%d, %d" and
     * "ulp:set=%d,init=%d" */
    uint8_t ulp_code_init;
    uint8_t ulp_code_set;
    uint8_t reserved_a1;
    /* 0x0a2: register_chipv7_phy()'s esp_phy_calibration_mode_t cal_mode
     * (esp_phy_init.h); the calibration bodies also test values 16 and 17 */
    uint8_t cal_mode;
    uint8_t reserved_a3[7];
    /* 0x0aa: tsens_dac_to_index() of I2C_SARADC_TSENS_DAC (tsens_temp_read1) */
    uint8_t tsens_dac_index;
    uint8_t reserved_ab[38];
    /* 0x0d1: I2C_BBPLL registers 9 and 10 saved by i2c_bbpll_set() and
     * restored by ram1_phy_wakeup_init() */
    uint8_t bbpll_reg9;
    uint8_t bbpll_reg10;
    uint8_t reserved_d3[7];
    /* 0x0da: "sar_dc_code=%d, sar_ref_code=%d" (phy_cal_print) */
    uint16_t sar_dc_code;
    uint16_t sar_ref_code;
    uint8_t reserved_de[6];
    /* 0x0e4: chan14_mic_enable(enable, power) */
    uint8_t chan14_mic_power;
    uint8_t reserved_e5;
    uint8_t chan14_mic_enable;
    uint8_t reserved_e7;
    /* 0x0e8: RTC_CNTL_ANA_CONF_REG saved by phy_get_adc_rand(1) */
    uint32_t ana_conf_saved;
    uint8_t reserved_ec[3];
    /* 0x0ef: phy_11p_set(enable, mode) */
    uint8_t p11_enable;
    uint8_t p11_mode;
    uint8_t reserved_f1;
    /* 0x0f2: esp_phy_init_data_t params[0..1] (register_chipv7_phy_init_param) */
    uint8_t init_data_param[2];
    /* 0x0f4: init data params[2..15], the PHY_TX_POWER_NUM per-rate
     * limits at PHY_TX_POWER_OFFSET (phy_init_data.h);
     * "wifi_init_power:" (phy_tx_gain_print), maximum in get_max_power() */
    uint8_t wifi_init_power[14];
    uint8_t reserved_102[30];
    /* 0x120: "param_flag: 0x%x" (phy_cal_print) */
    uint32_t param_flag;
    /* 0x124: "TXDC, " (phy_cal_print), five groups of four */
    uint16_t txdc[20];
    /* 0x14c: "TXIQ, " (mode 0) */
    uint16_t txiq[2];
    /* 0x150: "RXIQ, " prints the first two (mode 1);
     * phy_rfcal_data_check_value compares all four as RX IQ */
    uint16_t rxiq[4];
    /* 0x158: "CCT_LOAD, ", "CCT_STG1, ", "CCT_STG2, " print stage s as
     * cct[0][s], cct[1][s], cct[2][s]; get_txcap_data() picks cct[group]
     * from the channel */
    uint8_t cct[3][3];
    uint8_t reserved_161;
    /* 0x162: "LB_TXIQ, " */
    uint16_t lb_txiq;
    uint8_t reserved_164[2];
    /* 0x166: "rc_dout, %d; wifi: %d, %d, %d, %d, bt: %d, %d, %d, %d" */
    uint8_t rc_dout;
    uint8_t rc_wifi[4];
    uint8_t rc_bt[4];
    /* 0x16f: "wifi_pwctrl_atten, ", "wifi_cal_atten, ", "wifi_cal_power, %d" */
    uint8_t wifi_pwctrl_atten[3];
    uint8_t wifi_cal_atten[3];
    uint8_t wifi_cal_power;
    /* 0x176: "bt_cal_atten, ", "bt_pwctrl_atten, ", "bt_cal_power, %d" */
    uint8_t bt_cal_atten[3];
    uint8_t bt_pwctrl_atten[3];
    uint8_t bt_cal_power;
    uint8_t reserved_17d[3];
    /* 0x180: "BT_TXIQ, " */
    uint16_t bt_txiq;
    /* 0x182: "BT_TXDC, ", three groups of four */
    uint16_t bt_txdc[12];
    /* 0x19a: phy_tx_gain_print "bt_pagain:", "bt_diggain:", "wifi_diggain:",
     * "wifi_bbgain:", "wifi_pagain:" */
    uint8_t bt_pagain[16];
    uint8_t bt_diggain[16];
    uint8_t wifi_diggain[14];
    uint16_t wifi_bbgain[14];
    uint8_t wifi_pagain[14];
    /* 0x1f2: channel stored by chip_v7_set_chan_ana() */
    uint8_t channel;
    uint8_t reserved_1f3[7];
    /* 0x1fa: rom1_txpwr_cal_track "correct_power=%d,temp=%d %d", then copied
     * to wifi_correct_power or bt_correct_power */
    int8_t correct_power;
    /* 0x1fb: "wifi_correct_power:%d", "bt_correct_power:%d" */
    uint8_t wifi_correct_power;
    uint8_t bt_correct_power;
    uint8_t reserved_1fd[4];
    /* 0x201: phy_cal_print "offset=%d" and "vdd33=%d" */
    uint8_t temp_offset;
    uint16_t vdd33;
    uint8_t reserved_204[12];
    /* 0x210: "temp_code_init=%d" */
    int16_t temp_code_init;
    uint8_t reserved_212[2];
    /* 0x214: temp_code at the last rfcal_track() recalibration, printed
     * as the previous value in "cal:temp=%d,%d" */
    int16_t cal_temp_code;
    uint8_t reserved_216;
    /* 0x217: phy_chan_pwr_backoff() */
    uint8_t chan_pwr_backoff;
    /* 0x218: phy_current_level_set() */
    uint8_t current_level;
    uint8_t reserved_219[3];
    /* 0x21c: "RXDC_CHAN_WIFI, ", "RXDC_RFRX_BT, ", "RXDC_RFRX_WIFI, ",
     * "RXDC_RXBB_WIFI, " (phy_cal_print), the tables chip_v7_set_chan_misc
     * hands to wr_rx_gain_mem() */
    uint32_t rxdc_chan_wifi[42];
    uint32_t rxdc_rfrx_bt[9];
    uint32_t rxdc_rfrx_wifi[8];
    uint32_t rxdc_rxbb_wifi[4];
    uint8_t reserved_318;
    /* 0x319: I2C_BBPLL registers 4 and 5 saved by i2c_bbpll_set() and
     * rewritten by ram1_fe_i2c_reg_renew() */
    uint8_t bbpll_reg4;
    uint8_t bbpll_reg5;
    uint8_t reserved_31b[4];
    /* 0x31f: phy_bbpll_en_usb(bool en), esp_private/phy.h; i2c_bbpll_set()
     * leaves I2C_BBPLL_EN_USB alone when it is set */
    uint8_t bbpll_en_usb;
    /* 0x320: phy_init_param_set(uint8_t param), esp_phy_init.h: "1 means
     * combo module"; bb_init() then leaves Wi-Fi RX disabled */
    uint8_t combo_module;
    uint8_t reserved_321[35];
    /* 0x344: "rx_delta=%d, rx_sat=%d" (phy_cal_print) */
    uint8_t rx_delta;
    uint8_t reserved_345[3];
    uint8_t rx_sat;
    /* 0x349: phy_track_temp_debug(uint8_t debug_flag, uint8_t track_temp),
     * esp_private/phy.h */
    uint8_t track_temp_debug_flag;
    uint8_t track_temp_delta;
    uint8_t reserved_34b;
};

_Static_assert(sizeof(struct phy_param) == 844, "phy_param size");
_Static_assert(offsetof(struct phy_param, temp_code) == 0x092, "temp_code");
_Static_assert(offsetof(struct phy_param, pll_track_temp_code) == 0x094, "pll_track_temp_code");
_Static_assert(offsetof(struct phy_param, most_tpw) == 0x098, "most_tpw");
_Static_assert(offsetof(struct phy_param, target_power_backoff) == 0x09a, "target_power_backoff");
_Static_assert(offsetof(struct phy_param, bt_power_track) == 0x09d, "bt_power_track");
_Static_assert(offsetof(struct phy_param, ulp_code_init) == 0x09f, "ulp_code_init");
_Static_assert(offsetof(struct phy_param, ulp_code_set) == 0x0a0, "ulp_code_set");
_Static_assert(offsetof(struct phy_param, cal_mode) == 0x0a2, "cal_mode");
_Static_assert(offsetof(struct phy_param, tsens_dac_index) == 0x0aa, "tsens_dac_index");
_Static_assert(offsetof(struct phy_param, bbpll_reg9) == 0x0d1, "bbpll_reg9");
_Static_assert(offsetof(struct phy_param, bbpll_reg10) == 0x0d2, "bbpll_reg10");
_Static_assert(offsetof(struct phy_param, sar_dc_code) == 0x0da, "sar_dc_code");
_Static_assert(offsetof(struct phy_param, sar_ref_code) == 0x0dc, "sar_ref_code");
_Static_assert(offsetof(struct phy_param, chan14_mic_power) == 0x0e4, "chan14_mic_power");
_Static_assert(offsetof(struct phy_param, chan14_mic_enable) == 0x0e6, "chan14_mic_enable");
_Static_assert(offsetof(struct phy_param, ana_conf_saved) == 0x0e8, "ana_conf_saved");
_Static_assert(offsetof(struct phy_param, p11_enable) == 0x0ef, "p11_enable");
_Static_assert(offsetof(struct phy_param, p11_mode) == 0x0f0, "p11_mode");
_Static_assert(offsetof(struct phy_param, init_data_param) == 0x0f2, "init_data_param");
_Static_assert(offsetof(struct phy_param, wifi_init_power) == 0x0f4, "wifi_init_power");
_Static_assert(offsetof(struct phy_param, param_flag) == 0x120, "param_flag");
_Static_assert(offsetof(struct phy_param, txdc) == 0x124, "txdc");
_Static_assert(offsetof(struct phy_param, txiq) == 0x14c, "txiq");
_Static_assert(offsetof(struct phy_param, rxiq) == 0x150, "rxiq");
_Static_assert(offsetof(struct phy_param, cct) == 0x158, "cct");
_Static_assert(offsetof(struct phy_param, lb_txiq) == 0x162, "lb_txiq");
_Static_assert(offsetof(struct phy_param, rc_dout) == 0x166, "rc_dout");
_Static_assert(offsetof(struct phy_param, rc_wifi) == 0x167, "rc_wifi");
_Static_assert(offsetof(struct phy_param, rc_bt) == 0x16b, "rc_bt");
_Static_assert(offsetof(struct phy_param, wifi_pwctrl_atten) == 0x16f, "wifi_pwctrl_atten");
_Static_assert(offsetof(struct phy_param, wifi_cal_atten) == 0x172, "wifi_cal_atten");
_Static_assert(offsetof(struct phy_param, wifi_cal_power) == 0x175, "wifi_cal_power");
_Static_assert(offsetof(struct phy_param, bt_cal_atten) == 0x176, "bt_cal_atten");
_Static_assert(offsetof(struct phy_param, bt_pwctrl_atten) == 0x179, "bt_pwctrl_atten");
_Static_assert(offsetof(struct phy_param, bt_cal_power) == 0x17c, "bt_cal_power");
_Static_assert(offsetof(struct phy_param, bt_txiq) == 0x180, "bt_txiq");
_Static_assert(offsetof(struct phy_param, bt_txdc) == 0x182, "bt_txdc");
_Static_assert(offsetof(struct phy_param, bt_pagain) == 0x19a, "bt_pagain");
_Static_assert(offsetof(struct phy_param, bt_diggain) == 0x1aa, "bt_diggain");
_Static_assert(offsetof(struct phy_param, wifi_diggain) == 0x1ba, "wifi_diggain");
_Static_assert(offsetof(struct phy_param, wifi_bbgain) == 0x1c8, "wifi_bbgain");
_Static_assert(offsetof(struct phy_param, wifi_pagain) == 0x1e4, "wifi_pagain");
_Static_assert(offsetof(struct phy_param, channel) == 0x1f2, "channel");
_Static_assert(offsetof(struct phy_param, correct_power) == 0x1fa, "correct_power");
_Static_assert(offsetof(struct phy_param, wifi_correct_power) == 0x1fb, "wifi_correct_power");
_Static_assert(offsetof(struct phy_param, bt_correct_power) == 0x1fc, "bt_correct_power");
_Static_assert(offsetof(struct phy_param, temp_offset) == 0x201, "temp_offset");
_Static_assert(offsetof(struct phy_param, vdd33) == 0x202, "vdd33");
_Static_assert(offsetof(struct phy_param, temp_code_init) == 0x210, "temp_code_init");
_Static_assert(offsetof(struct phy_param, cal_temp_code) == 0x214, "cal_temp_code");
_Static_assert(offsetof(struct phy_param, chan_pwr_backoff) == 0x217, "chan_pwr_backoff");
_Static_assert(offsetof(struct phy_param, current_level) == 0x218, "current_level");
_Static_assert(offsetof(struct phy_param, rxdc_chan_wifi) == 0x21c, "rxdc_chan_wifi");
_Static_assert(offsetof(struct phy_param, rxdc_rfrx_bt) == 0x2c4, "rxdc_rfrx_bt");
_Static_assert(offsetof(struct phy_param, rxdc_rfrx_wifi) == 0x2e8, "rxdc_rfrx_wifi");
_Static_assert(offsetof(struct phy_param, rxdc_rxbb_wifi) == 0x308, "rxdc_rxbb_wifi");
_Static_assert(offsetof(struct phy_param, bbpll_reg4) == 0x319, "bbpll_reg4");
_Static_assert(offsetof(struct phy_param, bbpll_reg5) == 0x31a, "bbpll_reg5");
_Static_assert(offsetof(struct phy_param, bbpll_en_usb) == 0x31f, "bbpll_en_usb");
_Static_assert(offsetof(struct phy_param, combo_module) == 0x320, "combo_module");
_Static_assert(offsetof(struct phy_param, rx_delta) == 0x344, "rx_delta");
_Static_assert(offsetof(struct phy_param, rx_sat) == 0x348, "rx_sat");
_Static_assert(offsetof(struct phy_param, track_temp_debug_flag) == 0x349, "track_temp_debug_flag");
_Static_assert(offsetof(struct phy_param, track_temp_delta) == 0x34a, "track_temp_delta");

/*
 * Offset of the phy_param image inside esp_phy_calibration_data_t
 * (version[4], mac[6], then opaque[]): phy_rfcal_data_sub() copies
 * phy_param to calibration data offset 12 onward.
 */
#define PHY_PARAM_CAL_DATA_OFFSET 12u
/* phy_rfcal_data_check() keeps the image checksum right after it. */
#define PHY_CAL_DATA_CHECKSUM_OFFSET \
    (PHY_PARAM_CAL_DATA_OFFSET + sizeof(struct phy_param))

extern struct phy_param phy_param;

/*
 * Byte view of the same object, for offsets that are still reserved_<offset>
 * and for byte-wise reads of a wider field that the retail code does as bytes.
 */
#define PHY_PARAM_BYTES ((uint8_t *)&phy_param)

#endif /* PHY_PHY_PARAM_H */
