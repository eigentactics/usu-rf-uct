/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_init.o .text.phy_get_romfunc_addr. */
#include <stdint.h>

extern void **g_phyFuns;
extern uint8_t phy_param[];
extern void **phy_get_romfuncs(void);
extern void rom_phy_param_addr(void *param);
extern void ram_bt_get_tx_gain(void);
extern void ram_bt_set_tx_gain(void);
extern void ram_bt_track_tx_power(void);
extern void ram_chip_i2c_readReg(void);
extern void ram_chip_i2c_writeReg(void);
extern void ram_disable_wifi_agc(void);
extern void ram_enable_wifi_agc(void);
extern void ram_fe_i2c_reg_renew(void);
extern void ram_get_i2c_hostid(void);
extern void ram_i2c_master_reset(void);
extern void ram_iq_est_enable(void);
extern void ram_phy_dis_hw_set_freq(void);
extern void ram_phy_en_hw_set_freq(void);
extern void ram_phy_i2c_init1(void);
extern void ram_pll_vol_cal(void);
extern void ram_read_sar2_code(void);
extern void ram_set_chan_cal_interp(void);
extern void ram_set_noise_floor(void);
extern void ram_set_pbus_reg(void);
extern void ram_set_txcap_reg(void);
extern void ram_temp_to_power(void);
extern void ram_tsens_code_read(void);
extern void ram_tsens_temp_read(void);
extern void ram_txpwr_cal_track(void);
extern void ram_wifi_get_tx_gain(void);
extern void ram_wifi_set_tx_gain(void);
extern void ram_wifi_track_tx_power(void);
extern void ram_wifi_tx_dig_gain(void);
extern void ram_write_pll_cap(void);
extern void spur_coef_cfg_new(void);

void phy_get_romfunc_addr(void)
{
    void **funcs = phy_get_romfuncs();

    g_phyFuns = funcs;
    funcs[0x144 / 4] = (void *)ram_temp_to_power;
    funcs[0x208 / 4] = (void *)ram_pll_vol_cal;
    funcs[0x264 / 4] = (void *)ram_wifi_set_tx_gain;
    funcs[0x228 / 4] = (void *)ram_wifi_get_tx_gain;
    funcs[0x218 / 4] = (void *)ram_bt_get_tx_gain;
    funcs[0x15c / 4] = (void *)ram_get_i2c_hostid;
    funcs[0x268 / 4] = (void *)ram_txpwr_cal_track;
    funcs[0x224 / 4] = (void *)ram_wifi_tx_dig_gain;
    funcs[0x8 / 4] = (void *)ram_disable_wifi_agc;
    funcs[0xc / 4] = (void *)ram_enable_wifi_agc;
    funcs[0x128 / 4] = (void *)ram_read_sar2_code;
    funcs[0x22c / 4] = (void *)ram_fe_i2c_reg_renew;
    funcs[0x20c / 4] = (void *)ram_write_pll_cap;
    funcs[0x288 / 4] = (void *)ram_bt_track_tx_power;
    funcs[0x28c / 4] = (void *)ram_wifi_track_tx_power;
    funcs[0x1e4 / 4] = (void *)ram_tsens_code_read;
    funcs[0x258 / 4] = (void *)ram_tsens_temp_read;
    funcs[0xc8 / 4] = (void *)ram_set_pbus_reg;
    funcs[0x204 / 4] = (void *)ram_phy_dis_hw_set_freq;
    funcs[0x200 / 4] = (void *)ram_phy_en_hw_set_freq;
    funcs[0x80 / 4] = (void *)ram_set_noise_floor;
    funcs[0x270 / 4] = (void *)ram_bt_set_tx_gain;
    funcs[0x18c / 4] = (void *)ram_chip_i2c_writeReg;
    funcs[0x16c / 4] = (void *)ram_chip_i2c_readReg;
    funcs[0x254 / 4] = (void *)ram_phy_i2c_init1;
    funcs[0x234 / 4] = (void *)ram_i2c_master_reset;
    funcs[0xfc / 4] = (void *)ram_set_chan_cal_interp;
    funcs[0x54 / 4] = (void *)spur_coef_cfg_new;
    funcs[0x100 / 4] = (void *)ram_set_txcap_reg;
    funcs[0xf0 / 4] = (void *)ram_iq_est_enable;
    rom_phy_param_addr(phy_param);
}
