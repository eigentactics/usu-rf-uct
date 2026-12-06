/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The helper declarations describe the RV32 integer-register interface. */
typedef uint32_t word;

#define D0(f) extern void f(void);
#define D1(f) extern void f(word);
#define D2(f) extern void f(word, word);
#define D3(f) extern void f(word, word, word);
#define D4(f) extern void f(word, word, word, word);
#define R0(f) extern word f(void);
#define R1(f) extern word f(word);

extern int command_strcmp(const char *, const char *) __asm__("strcmp");
extern int phy_printf(const char *, ...);
extern void run_para_array_clear(void *, word);
D0(rftest_pll_track)
extern void WifiTxStart(word, word, word, word, word, word);
D1(cbw40m_en)
D1(tx_contin_en)
extern void wifitxout(void *, word);
extern void wifiscwout(void *);
D3(phy_txtone_start)
extern void esp_tx_func(void *, word);
extern void esp_rx_func(void *);
D1(WifiRxStart)
extern void FillTxPacket(word, word, word, word, word, word,
                         word, word, word, word, word, word);
D0(rftest_init)
D0(phy_close_rf)
D1(phy_close_lna)
D2(RF_init_sel)
D2(RF_init_ram_sel)
D2(esp_chg_freqoff)
extern void start_tx_tone(word, word, word, word, word, word);
extern void start_tx_tone_step(word, word, word, word, word, word);
D1(stop_tx_tone)
extern void adctrig(word, word, word, word, word, word, word, word, word);
D4(flash_test_init)
extern void register_chipv7_phy_init_param(void *);
extern void read_flash(void *);
D0(bb_init)
D0(mac_init)
extern void pbus_rx_dco_cal(word, void *, word, word, word);
D2(phy_set_freq)
D2(rftest_set_chan)
D2(chip_v7_set_chan)
D1(target_power_backoff)
D4(force_tx_gain)
D4(force_ble_tx_gain)
D0(check_noise_floor1)
R0(phy_get_noise_floor)
R0(phy_get_rssi)
D1(phy_set_most_tpw)
R0(phy_get_most_tpw)
D2(accumiq)
D0(phy_init)
D1(chip_v7_set_chan_offset)
D0(rf_init)
D0(esp_origin_mac)
D0(module_test_cal_print)
D2(get_rx_buffer)
D2(get_rx_buffer1)
D4(test_txtone_pwr)
R1(pocket_sar_power)
D1(phy_get_adc_rand)
extern void set_pbus_mem_debug(word, word, word, word, word,
                               word, word, word, word, word);
D0(burn_in_test)
R0(phy_get_vdd33)
D3(set_rf_freq_offset)
D0(rc_cal)
D4(force_iq_set)
extern void txdc_cal_init(void *, word, word, word);
D2(phy_track_temp_debug)
D1(rfcal_track)
D0(tx_cap_init)
D0(txpwr_offset)
D1(tx_pwctrl_init)
D0(txiq_cal_init)
D0(bt_txiq_cal)
D0(bt_tx_pwctrl_init)
D2(set_rx_gain_table)
D2(test_rf_cal_level)
D0(rf_cal_data_clear)
D2(esp_set_bt_correct)
D1(esp_set_wifi_index)
extern word meas_tone_pwr_db(word, word, word);
extern void tx_ack_test(word, word, word, word, word, word,
                        word, word, word, word);
extern void tx_ack_init(word, word, word, word, word, word);
extern void tx_ack_start(word, word, word, word, void *);
D3(remove_11b_4p8G_spur)
D0(phy_wakeup_init)
D0(phy_test_init)
D2(rfpll_cal_time)
D0(get_rf_freq_init)
D2(force_txtone)
D2(test_mem_time)
R0(get_tx_rate)
D1(set_rx_sense)
D0(close_peri)
R1(get_tone_sar_dout)
R1(get_power_db)
D0(pwdet_code_cal)
R0(rom1_tsens_temp_read)
D1(phy_bt_power_track)
D0(rx_gain_comp)
D0(tx_chan_atten)
D1(rx_chan_noise)
D0(rx_chan_noise_all)
R0(get_iq_est_pwr)
extern void dc_iq_est_test(word, word, void *, void *);
D2(phy_freq_mem_backup)
D2(set_tx_power)
D1(bt_rx_force)
D2(ram1_wifi_set_tx_gain)
D1(rom1_bt_set_tx_gain)
D0(rx_2440m_opt)
extern void phy_ftm_delay_cal(void *, word);
extern void esp_txrx_test(word, word, word, word, word, word, word, word);
D0(esp_en_reboot)
D4(rw_le_pq_slave_test)
extern void le_master_test(word, word, word, word, word);
D1(internal_vol_test)
D0(phy_i2c_check)
D3(dig_gpio_out)
D4(gpio_output_set)
R1(dig_gpio_in)
extern void ESP_TEST_GPIO(void *, void *, word);
D0(CMDSTOP_GPIO)
D0(ate_adc_for_module)
D4(adc_check_for_module_by_gpio_out0)
D1(phy_current_level_set)
D1(ate_rxdc_remain_check)
extern void bt_bb_tx_cca_set(word, word, word, word, word,
                             word, word, word, word, word);
R0(chip726_phyrom_version_num)
extern void erase_flash(void *);
extern void write_flash(void *);
D3(bt_tx_tone)
D1(phy_2480m_opt)
R1(phy_corr_pwr_sum)
R0(read_hw_noisefloor)
extern void rf_freq_debug(word, word, word, word, word, word, word);
D0(phy_enable_low_rate)
D0(phy_disable_low_rate)
D3(force_rx_gain)
D3(force_txon_mode)
D2(phy_11p_set)
D2(test_div_adc)
R0(get_tx_rate_pwr)
D1(rom2_pll_cap_mem_update)
D0(phy_set_11b_param)
D0(cpu_reset)
extern word esp_get_rx_result(void *);
D1(phy_chan_pwr_backoff)
D1(rx_11b_opt)
D0(bt_testmode_init)
D0(freq_stable_test)
D2(phy_set_cca_cnt)
extern void phy_get_cca_cnt(void *);
D0(rxdc_cal_flag_test)
D4(rfrx_sat_cal_init)
D1(bt_bb_target_set)
D1(pbus_print)
D1(phy_internal_ldo_debug)
D1(phy_sar2_en_test)
D1(phy_rx_gain_check)
extern word adc1_atten3_vol_get_for_special_modult_test(word, word);
D1(phy_timer_intr_init)

#undef D0
#undef D1
#undef D2
#undef D3
#undef D4
#undef R0
#undef R1

extern uint8_t tx_cbw40m_en, rx_2440_opt_en, rx_2440_print_en, tx_reg_opt;
extern uint8_t txtone_enable, flash_test_enable, adaptive_test_en, lr_enable;
extern uint8_t phy_tx_pwr_track_en, phy_tx_pwr_correct_en, phy_tx_pwr_print_en;
extern uint8_t rssi_min_max_print, init_param_default[128], phy_param[844];
extern word short_gi_enable, flash_clk, flash_clk_drv, flash_data_drv;
extern word tx_pa_bb_gain, wifi_ht20, wifi_ht40, freq_rx_cal_en;
extern void **g_phyFuns;

typedef uint32_t mem32 __attribute__((__may_alias__));
typedef uint16_t mem16 __attribute__((__may_alias__));

#define M32(p) (*(volatile mem32 *)(p))
#define M16(p) (*(volatile mem16 *)(p))
#define M8(p)  (*(volatile uint8_t *)(p))
#define REG(a) M32((uintptr_t)(a))
#define CLOCK  REG(0x60035000u)
#define W(i) M32(p + 4u * (i))
#define I(i) ((int32_t)W(i))
#define B(i) M8(p + 4u * (i))
#define S(i) ((int8_t)B(i))
#define H(i) M16(p + 4u * (i))
#define T(i) ((int16_t)H(i))
#define PS(i) ((int16_t)M16(phy_param + (i)))
#define MATCH(s) (command_strcmp(cmd, (s)) == 0)

typedef void (*fv0)(void);
typedef void (*fv1)(word);
typedef void (*fv3)(word, word, word);
typedef void (*fv4)(word, word, word, word);
typedef void (*fv6)(word, word, word, word, word, word);
typedef word (*fr0)(void);
typedef word (*fr1)(word);
typedef word (*fr2)(word, word);
typedef word (*fr3)(word, word, word);
typedef word (*fr5)(word, word, word, word, word);
#define PHY(off, type) ((type)g_phyFuns[(off) / 4u])

#define DONE return 1u
#define ECHO() phy_printf("%s\n", cmd)
#define NL() phy_printf("\n")
#define LOG1() phy_printf("%s %d\n", cmd, I(0))
#define LOG2() phy_printf("%s %d %d\n", cmd, I(0), I(1))
#define LOG3() phy_printf("%s %d %d %d\n", cmd, I(0), I(1), I(2))
#define DEC(v) phy_printf("%d\n", (int32_t)(v))
#define HEX(v) phy_printf("0x%x\n", (word)(v))
#define CLEAR_CAL() (M32(phy_param + 288) = 0)
#define DO(s, ...) if (MATCH(s)) { __VA_ARGS__; DONE; }
#define SAY(s, ...) DO(s, __VA_ARGS__; ECHO())
#define LINE(s, ...) DO(s, __VA_ARGS__; NL())
#define ONE(s, ...) DO(s, __VA_ARGS__; LOG1())
#define TWO(s, ...) DO(s, __VA_ARGS__; LOG2())

uint32_t run_rftest_case(void *command, void *parameters, uint32_t count)
{
    const char *cmd = command;
    uint8_t *p = parameters;

    run_para_array_clear(parameters, count);
    if (!MATCH("temp_read"))
        rftest_pll_track();

    DO("WifiTxStart",
        word n = W(1);
        if ((int32_t)n <= 0)
            phy_printf("wifi tx out: 0x%x 0x%x 0x%x 0x%x 0x%x 0x%x\n",
                       W(0), n, W(2), W(3), W(4), W(5));
        WifiTxStart(W(0), W(1), W(2), W(3), W(4), W(5));
        phy_printf(" Tx Over, tx_state:0x%x!\n", REG(0x60033c68u) & 255u))
    DO("tx_cbw40m_en",
        int v = (uint8_t)W(0);
        tx_cbw40m_en = v;
        phy_printf("%s: %d\n", cmd, v))
    DO("cbw40m_en", cbw40m_en(B(0)))
    DO("short_gi_enable",
        word v = W(0);
        short_gi_enable = v;
        phy_printf("%s=%d\n", cmd, (int32_t)v))
    DO("tx_contin_en", tx_contin_en(B(0)))
    DO("wifitxout", wifitxout(parameters, count))
    DO("wifiscwout", wifiscwout(parameters))
    DO("phy_txtone_start",
        phy_txtone_start(H(0), T(1), B(2));
        phy_printf("%s,freq=%d,offset=%d,atten=%d\n", cmd, I(0), I(1), I(2)))
    DO("esp_tx", esp_tx_func(parameters, count))
    DO("esp_rx", esp_rx_func(parameters))
    DO("WifiRxStart", ECHO(); WifiRxStart(W(0)))
    SAY("FillTxPacket",
        FillTxPacket(W(0), W(1), W(2), W(3), W(4), W(5),
                     W(6), W(7), W(8), W(9), W(10), W(11)))
    DO("rd", HEX(REG(W(0))))
    DO("rd_dport", HEX(REG(W(0))))
    DO("wr_dport", REG(W(0)) = W(1); HEX(REG(W(0))))
    DO("wr", REG(W(0)) = W(1); HEX(REG(W(0))))
    DO("rftest_init", rftest_init())
    SAY("phy_close_rf", phy_close_rf())
    ONE("phy_close_lna", phy_close_lna(B(0)))
    DO("RF_init_sel", RF_init_sel(B(0), W(1)))
    DO("RF_init_ram_sel", RF_init_ram_sel(B(0), W(1)))
    DO("esp_chg_freqoff", esp_chg_freqoff(S(0), W(1)))
    DO("rx_2440_opt_en",
        word a = W(0), b = W(1);
        rx_2440_opt_en = a;
        rx_2440_print_en = b;
        phy_printf("%s %d %d\n", cmd, (int32_t)a, (int32_t)b))
    DO("tx_reg_opt",
        word v = W(0);
        tx_reg_opt = v;
        phy_printf("%s %d\n", cmd, (int32_t)v))
    DO("RdMem",
        word addr = W(0);
        for (;;) {
            word base = W(0), size = W(1);
            if (addr >= base + size)
                break;
            word v = REG(addr);
            addr += 4;
            phy_printf("0x%x ", v);
        }
        NL())
    DO("sm",
        word addr = W(0), mask = W(1);
        REG(addr) |= mask;
        addr = W(0);
        phy_printf("reg 0x%x=0x%x\n", addr, REG(addr)))
    DO("cm",
        word addr = W(0), mask = W(1);
        REG(addr) &= ~mask;
        addr = W(0);
        phy_printf("reg 0x%x=0x%x\n", addr, REG(addr)))
    DO("gb",
        word addr = W(0), lo = W(2);
        word v = REG(addr), hi = W(1);
        HEX((v >> (lo & 31u)) & ((1u << ((hi - lo + 1u) & 31u)) - 1u)))
    DO("ri", HEX(PHY(428, fr3)(B(0), B(1), B(2))))
    SAY("wi", PHY(436, fv4)(B(0), B(1), B(2), B(3)))
    SAY("wim", PHY(444, fv6)(B(0), B(1), B(2), B(3), B(4), B(5)))
    DO("rim", HEX(PHY(440, fr5)(B(0), B(1), B(2), B(3), B(4))))
    SAY("pbus_debugmode", PHY(468, fv0)())
    SAY("pbus_workmode", PHY(472, fv0)())
    SAY("pbus", PHY(460, fv3)(B(0), B(1), H(2)))
    DO("pbus_rd", HEX(PHY(464, fr2)(B(0), B(1))))
    SAY("txtone",
        word a = W(0), d = W(3);
        txtone_enable = (a | d) != 0;
        start_tx_tone(a, W(1), W(2), d, W(4), W(5)))
    SAY("txtone_step",
        word a = W(0), d = W(3);
        txtone_enable = (a | d) != 0;
        start_tx_tone_step((uint8_t)a, T(1), B(2), (uint8_t)d, T(4), B(5)))
    SAY("stoptone", txtone_enable = 0; stop_tx_tone(W(0)))
    SAY("adctrig", adctrig(W(0), W(1), W(2), W(3), W(4),
                            W(5), W(6), W(7), W(8)))
    DO("flash_test_init",
        flash_test_init(W(0), W(1), W(2), W(3));
        phy_printf("flash_test_init clk_div=%d, clk_drv=%d, data_drv=%d, flash_mode=%d, done\n",
                   I(0), I(1), I(2), I(3)))
    DO("flash_test_enable",
        int v = (uint8_t)W(0);
        flash_test_enable = v;
        phy_printf("flash_test_enable=%d\n", v))
    DO("flash_driver_read",
        phy_printf("flash_test_enable=%d, flash_freq=%d, flash_clk_drv=%d, flash_data_drv=%d\n",
                   (int)flash_test_enable, (int32_t)flash_clk,
                   (int32_t)flash_clk_drv, (int32_t)flash_data_drv))
    DO("init_para_chg",
        if (W(0) == 1u) {
            word index = W(1);
            init_param_default[index] = W(2);
        }
        register_chipv7_phy_init_param(init_param_default);
        word index = W(1);
        phy_printf("init_param_default[%d]=0x%x\n", (int32_t)index,
                   (unsigned)init_param_default[index]))
    DO("read_flash", read_flash(parameters))
    ONE("bb_init", CLEAR_CAL(); phy_param[162] = W(0); bb_init())
    SAY("mac_init", mac_init())
    DO("rxdc_cal",
        _Alignas(4) int16_t dc[4] = {256, 256, 256, 256};
        PHY(84, fv1)(1);
        PHY(80, fv1)(1);
        pbus_rx_dco_cal(4000, dc, 10, 1, 1);
        phy_printf("%d, %d, %d, %d\n", dc[0], dc[1], dc[2], dc[3]))
    DO("phy_set_freq",
        int f = (uint16_t)W(0), off = T(1);
        phy_set_freq(f, off);
        phy_printf("%s, freq=%d, freq_offset=%d\n", cmd, f, off))
    DO("RFChannelSel",
        word a = B(0), b = B(1), start = CLOCK;
        rftest_set_chan(a, b);
        word elapsed = CLOCK - start;
        phy_printf("%s %d %d, %dus\n", cmd, I(0), I(1), (int32_t)elapsed))
    DO("set_chan",
        chip_v7_set_chan(S(0), S(1));
        phy_printf(" %s %d %d\n", cmd, I(0), I(1)))
    DO("target_power_backoff",
        target_power_backoff(S(0));
        phy_printf("%s %d dB set ok!\n", cmd, S(0) / 4))
    DO("set_tx_gain",
        word a = H(0), b = H(1), d = B(3), c = S(2);
        M16(&tx_pa_bb_gain) = a;
        M16((uint8_t *)&tx_pa_bb_gain + 2) = b;
        force_tx_gain(a, b, c, d);
        phy_printf("%s,0x%x,0x%x,%d,%d\n", cmd, W(0), W(1), (int)S(2), I(3)))
    DO("set_ble_tx_gain",
        word a = H(0), b = H(1), d = B(3), c = S(2);
        M16(&tx_pa_bb_gain) = a;
        M16((uint8_t *)&tx_pa_bb_gain + 2) = b;
        force_ble_tx_gain(a, b, c, d);
        phy_printf("%s, 0x%x,0x%x,%d,%d\n", cmd, W(0), W(1), (int)S(2), I(3)))
    DO("check_noise_floor", check_noise_floor1(); DEC(REG(0x6001c050u) | ~1023u))
    DO("phy_get_noise_floor", DEC(phy_get_noise_floor()))
    DO("phy_get_rssi", DEC(phy_get_rssi()))
    DO("phy_set_most_tpw",
        phy_set_most_tpw(S(0));
        phy_printf("%s: %d\n", cmd, I(0)))
    DO("phy_get_most_tpw", phy_printf("%s: %d\n", cmd, (int32_t)phy_get_most_tpw()))
    if (MATCH("set_tx_dig_gain"))
        return 1u;
    DO("accumiq", accumiq(W(0), W(1)))
    DO("phy_init",
        word start = CLOCK;
        phy_init();
        phy_printf("%s %dus\n", cmd, (int32_t)(CLOCK - start)))
    DO("set_chan_offset",
        int offset = T(0);
        chip_v7_set_chan_offset(offset);
        phy_printf("freq: %d %dkhz %d\n", I(0), offset, (int)PS(224)))
    SAY("rf_init", CLEAR_CAL(); rf_init())
    DO("esp_origin_mac", esp_origin_mac())
    DO("print_ver",
        phy_printf("phy_version: %d.%d, %s, %s\n", 12, 35, "Apr 13 2026", "18:46:26"))
    DO("init_print", module_test_cal_print(); phy_printf("print end\n"))
    LINE("get_rx_buffer",
         phy_printf("%s: %d, 0x%x\n", cmd, I(0), W(1));
         get_rx_buffer(B(0), W(1)))
    LINE("get_rx_buffer1",
         phy_printf("%s: %d, 0x%x\n", cmd, I(0), W(1));
         get_rx_buffer1(B(0), W(1)))
    DO("dig_11b_filter_sel",
        word v = W(0), reg = REG(0x6001c400u);
        REG(0x6001c400u) = (reg & ~0x6000u) | ((v << 13) & 0x6000u);
        phy_printf("%s: %d\n", cmd, I(0)))
    LINE("test_txtone_pwr", test_txtone_pwr(W(0), W(1), W(2), T(3)))
    DO("txpwr_track_en",
        uint8_t v = B(0);
        phy_param[157] = v;
        phy_tx_pwr_track_en = v;
        phy_tx_pwr_correct_en = W(1);
        phy_tx_pwr_print_en = W(2);
        PHY(368, fv1)(1);
        phy_printf("%s: track_en=%d, correct_en=%d, print_en=%d\n", cmd,
                   (int)phy_tx_pwr_track_en, (int)phy_tx_pwr_correct_en,
                   (int)phy_tx_pwr_print_en))
    DO("packet_pwdet_out", DEC(pocket_sar_power(B(0))))
    ONE("adc_rand", phy_get_adc_rand(B(0)))
    DO("set_pbus_mem", set_pbus_mem_debug(H(0), H(1), H(2), H(3), H(4),
                                         H(5), H(6), H(7), H(8), H(9)))
    DO("rssi_min_max_print",
        word v = W(0);
        rssi_min_max_print = v;
        phy_printf("%s=%d\n", cmd, (int32_t)v))
    DO("pll_cap_track_en",
        phy_param[156] = W(0);
        phy_printf("%s=%d\n", cmd, I(0)))
    SAY("burn_in_test", burn_in_test())
    DO("get_pll_vol", DEC(PHY(340, fr1)(1)))
    DO("phy_get_vdd33", DEC(phy_get_vdd33()))
    DO("pll_cap_print_en",
        int v = (uint8_t)W(0);
        phy_param[155] = v;
        phy_printf("%s=%d\n", cmd, v))
    DO("set_freq_time",
        word start = CLOCK;
        PHY(436, fv4)(98, 1, 1, 100);
        set_rf_freq_offset(phy_param[243], H(0), 0);
        word elapsed = CLOCK - start;
        phy_printf("%s, %d, %d\n", cmd, I(0), (int32_t)elapsed))
    DO("test_i2c_time",
        int write = (uint8_t)W(0);
        word start = CLOCK;
        for (unsigned i = 0; i < 100; ++i) {
            if (write)
                PHY(436, fv4)(107, 0, 10, 116);
            else
                (void)PHY(428, fr3)(107, 0, 10);
        }
        phy_printf("%s,%d,%d\n", cmd, write, (int32_t)(CLOCK - start)))
    SAY("rc_cal", CLEAR_CAL(); rc_cal())
    SAY("force_iq_set", force_iq_set(B(0), B(1), B(2), B(3)))
    SAY("txdc_cal",
        CLEAR_CAL();
        txdc_cal_init(phy_param + 292, 15, 32, 0);
        phy_printf("TXDC, ");
        for (unsigned i = 0; i < 20; ++i)
            phy_printf("%d,", (int)M16(phy_param + 292 + 2u * i)))
    SAY("rfcal_track", phy_track_temp_debug(B(0), 0); rfcal_track(0))
    SAY("tx_cap_init", CLEAR_CAL(); tx_cap_init())
    SAY("txpwr_offset", CLEAR_CAL(); txpwr_offset())
    SAY("tx_pwctrl_init", CLEAR_CAL(); tx_pwctrl_init(1))
    SAY("txiq_cal_init", CLEAR_CAL(); txiq_cal_init())
    SAY("bt_txiq_cal", CLEAR_CAL(); bt_txiq_cal())
    SAY("bt_tx_pwctrl_init", CLEAR_CAL(); bt_tx_pwctrl_init())
    ONE("test_rxgain_table", CLEAR_CAL(); set_rx_gain_table(2437, B(0)))
    DO("get_sar2_vol", DEC(PHY(336, fr1)(B(0))))
    DO("read_sar2_code", DEC(PHY(332, fr0)()))
    DO("test_rf_cal_level",
        test_rf_cal_level(B(0), W(1));
        phy_printf("test_rf_cal_level %d done,flash_addr 0x%x\n", I(0), W(1)))
    SAY("rf_cal_data_clear", rf_cal_data_clear())
    DO("esp_set_bt_correct", esp_set_bt_correct(B(0), S(1)))
    DO("esp_set_wifi_index", esp_set_wifi_index(S(0)))
    DO("meas_tone_pwr_db", DEC(meas_tone_pwr_db(S(0), T(1), H(2))))
    DO("tx_ack_test",
        tx_ack_test(W(0), W(1), B(2), H(3), W(4), W(5), W(6), W(7), B(8), B(9));
        phy_printf("%s:ap_addr0=0x%x, ap_addr1=0x%x, tx_rate=0x%x, tx_num=%d, tx_length=%d, backoff=%d, aifs=%d, delay_ms=%d, tx_cbw40=%d\n",
                   cmd, W(0), W(1), W(2), I(3), I(4), I(5), I(6), I(7), I(8)))
    DO("tx_ack_init",
        tx_ack_init(W(0), W(1), B(2), W(3), B(4), B(5));
        phy_printf("%s:ap_addr0=0x%x, ap_addr1=0x%x, tx_rate=0x%x, tx_length=%d,tx_cbw40=%d\n",
                   cmd, W(0), W(1), W(2), I(3), I(4)))
    DO("tx_ack_start",
        word result[5];
        tx_ack_start(H(0), W(1), W(2), W(3), result);
        phy_printf("rx_flag:0x%x,ack_num:%d,rssi:%d,rssi_max:%d,rssi_min:%d\n",
                   result[0], (int32_t)result[1], (int32_t)result[2],
                   (int32_t)result[3], (int32_t)result[4]);
        phy_printf("tx_ack_start: tx_num=%d, backoff=%d, aifs=%d, delay_ms=%d\n",
                   I(0), I(1), I(2), I(3)))
    DO("remove_11b_4p8G_spur", remove_11b_4p8G_spur(B(0), B(1), B(2)); LOG3())
    DO("phy_wakeup_init",
        word start = CLOCK;
        phy_wakeup_init();
        phy_printf("%s %dus\n", cmd, (int32_t)(CLOCK - start)))
    SAY("phy_test_init", phy_test_init())
    DO("rfpll_cal_time",
        rfpll_cal_time(B(0), B(1));
        phy_printf("%s: chan_freq=%d, mode=%d\n", cmd, I(0), I(1)))
    SAY("freq_init", CLEAR_CAL(); get_rf_freq_init())
    DO("force_txtone",
        force_txtone(W(0), W(1));
        phy_printf("%s atten=%d, delay_us=%d\n", cmd, I(0), I(1)))
    DO("test_mem_time",
        test_mem_time(B(0), B(1));
        phy_printf("%s read_en=%d, func_en=%d\n", cmd, I(0), I(1)))
    DO("get_tx_rate", phy_printf("txrate=%d\n", (int32_t)get_tx_rate()))
    DO("set_rx_sense",
        adaptive_test_en = 1;
        int rssi = S(0);
        set_rx_sense(rssi);
        phy_printf("%s: rssi=%d\n", cmd, rssi))
    LINE("close_peri", close_peri())
    DO("get_tone_sar_dout", DEC(get_tone_sar_dout(B(0))))
    DO("get_power_db",
        phy_printf("%s %d\n", cmd, (int32_t)get_power_db(M16(phy_param + 828))))
    SAY("pwdet_code_cal", pwdet_code_cal())
    DO("temp_read",
        int32_t temp = rom1_tsens_temp_read();
        phy_printf("temp=%d, init_temp=%d\n", temp, (int)PS(528)))
    DO("uart1_sel", ECHO())
    DO("btpwr_track_en",
        phy_bt_power_track(B(0));
        phy_printf("%s,%d\n", cmd, (int)phy_param[157]))
    LINE("rx_gain_comp", rx_gain_comp())
    LINE("tx_chan_atten", tx_chan_atten())
    LINE("rx_chan_noise", rx_chan_noise(B(0)))
    LINE("rx_chan_noise_all", rx_chan_noise_all())
    DO("set_noise_floor",
        int v = (int16_t)(0u - W(0));
        PHY(140, fv1)(v);
        phy_printf("%s %d\n", cmd, v))
    DO("get_iq_est_pwr", phy_printf("%ld\n", (long)(int32_t)get_iq_est_pwr()))
    DO("dc_iq_est",
        word result[6];
        dc_iq_est_test(1, H(0), result, result + 3);
        phy_printf("%d,%d,%d,%d,%d,%d\n",
                   (int32_t)result[0], (int32_t)result[1], (int32_t)result[2],
                   (int32_t)result[3], (int32_t)result[4], (int32_t)result[5]))
    DO("bt_pll_track_en", phy_printf("%s=%d\n", cmd, I(0)))
    DO("freq_mem_backup",
        phy_printf("%s, %d 0x%x\n", cmd, I(0), 0x3fcb0000u);
        phy_freq_mem_backup(B(0), 0x3fcb0000u))
    TWO("set_tx_power", set_tx_power(S(0), B(1)))
    ONE("bt_rx_force", bt_rx_force(B(0)))
    SAY("tx_gain_print", ram1_wifi_set_tx_gain(phy_param[498], 1); rom1_bt_set_tx_gain(1))
    DO("phy_temp_range_wifi",
        phy_printf("Init: %d %d\n", (int)PS(174), (int)PS(176));
        int a = T(0), b = T(1);
        M16(phy_param + 174) = a;
        M16(phy_param + 176) = b;
        phy_printf("Modify: %s %d %d\n", cmd, a, b))
    DO("phy_temp_range_bt",
        phy_printf("Init: %d %d\n", (int)PS(178), (int)PS(180));
        int a = T(0), b = T(1);
        M16(phy_param + 178) = a;
        M16(phy_param + 180) = b;
        phy_printf("Modify: %s %d %d\n", cmd, a, b))
    SAY("rx_2440m_opt", rx_2440m_opt())
    DO("ftm_delay_cal",
        word result[2];
        phy_ftm_delay_cal(result, B(0));
        phy_printf("%s %d %d %d\n", cmd, I(0), (int32_t)result[0], (int32_t)result[1]))
    DO("esp_txrx_test",
        esp_txrx_test(B(0), B(1), H(2), S(3), H(4), W(5), B(6), B(7));
        phy_printf("%s %d %d %d %d %d %d %d %d\n",
                   cmd, I(0), I(1), I(2), I(3), I(4), I(5), I(6), I(7)))
    DO("esp_en_reboot", esp_en_reboot())
    DO("le_slave_test",
        phy_printf("%s %d %d %d %d\n", cmd, I(0), I(1), I(2), I(3));
        rw_le_pq_slave_test(W(1), W(0), W(2), W(3)))
    DO("le_master_test",
        le_master_test(W(0), W(1), W(2), W(3), W(4));
        phy_printf("%s %d, %d, %d, %d %d\n", cmd, I(0), I(1), I(2), I(3), I(4)))
    SAY("internal_vol_test", internal_vol_test(1))
    DO("phy_i2c_check", phy_i2c_check())
    DO("gpio_output_set",
        dig_gpio_out(B(0), B(1), B(2));
        phy_printf("gpio_output_set: gpio_no=%d, out_set=%d, drv=%d\n", I(0), I(1), I(2)))
    DO("gpio_dis_output",
        gpio_output_set(0, 0, 0, 1u << (W(0) & 31u));
        phy_printf("gpio_dis_output: gpio_no=%d\n", I(0)))
    DO("gpio_input_get",
        word pin = W(0);
        word value = dig_gpio_in((uint8_t)pin);
        phy_printf("gpio_input_get: gpio_no=%d, get_value=%d\n", (int32_t)pin, (int32_t)value))
    DO("ESP_TEST_GPIO",
        word result[2];
        ESP_TEST_GPIO(parameters, result, 3);
        phy_printf("Input result:0x%x,0x%x\n", result[0], result[1]);
        CMDSTOP_GPIO())
    DO("cmdstop_gpio", CMDSTOP_GPIO(); phy_printf("GPIO END!\n"))
    DO("adc_check_for_module", ate_adc_for_module())
    DO("adc_io_check_for_module", adc_check_for_module_by_gpio_out0(W(0), W(1), W(2), W(3)))
    SAY("phy_disable_cca", PHY(16, fv0)())
    SAY("phy_enable_cca", PHY(20, fv0)())
    ONE("phy_current_level_set",
        phy_current_level_set(B(0));
        if (W(0) == 0)
            PHY(444, fv6)(97, 0, 5, 6, 6, 0);
        phy_init())
    SAY("rxdc_remain", ate_rxdc_remain_check(1))
    SAY("bt_tx_cca_set", bt_bb_tx_cca_set(W(0), W(1), W(2), W(3), W(4),
                                           W(5), W(6), W(7), W(8), W(9)))
    DO("rom_num", phy_printf("%s=%d\n", cmd, (int32_t)chip726_phyrom_version_num()))
    DO("erase_flash", erase_flash(parameters))
    DO("write_flash", write_flash(parameters))
    DO("bt_tx_tone", bt_tx_tone(W(0), W(1), W(2)))
    SAY("phy_2480m_opt", phy_2480m_opt(1))
    DO("phy_corr_pwr", DEC(phy_corr_pwr_sum(128)))
    DO("read_hw_noisefloor",
        phy_printf("read_hw_noisefloor %d\n", (int32_t)read_hw_noisefloor()))
    DO("rf_freq_debug", rf_freq_debug(B(0), B(1), H(2), H(3), B(4), B(5), B(6)))
    SAY("enable_lr", phy_enable_low_rate(); lr_enable = 1)
    SAY("disable_lr", phy_disable_low_rate(); lr_enable = 0)
    DO("force_rx_gain", force_rx_gain(B(0), B(1), B(2)); LOG3())
    DO("force_txon_mode", LOG3(); force_txon_mode(B(0), B(1), B(2)))
    DO("phy_11p_set",
        phy_11p_set(B(0), B(1));
        phy_printf("%s, enable=%d, mode=%d\n", cmd, I(0), I(1)))
    TWO("test_div_adc", test_div_adc(B(0), H(1)))
    DO("get_tx_rate_pwr", phy_printf("%s %d\n", cmd, (int32_t)get_tx_rate_pwr()))
    ONE("pll_cap_mem_update", rom2_pll_cap_mem_update(S(0)))
    SAY("phy_set_11b_param", phy_set_11b_param())
    DO("cpu_reset", cpu_reset())
    DO("esp_get_rx_result",
        word result[3];
        word flag = esp_get_rx_result(result);
        phy_printf("%s: %d, %d, %d, flag=%d\n", cmd,
                   (int32_t)result[0], (int32_t)result[1], (int32_t)result[2], (int32_t)flag))
    DO("phy_chan_pwr_backoff",
        phy_chan_pwr_backoff(S(0));
        phy_printf("%s, %d dBm\n", cmd, I(0)))
    ONE("rx_11b_opt", rx_11b_opt(B(0)))
    DO("get_rfcal_num", phy_printf("%s %d\n", cmd, 860))
    SAY("bt_init", bt_testmode_init())
    DO("phy_param_set",
        uint8_t mode = B(0);
        phy_param[798] = mode;
        if (mode == 1) {
            M16(&wifi_ht20) = W(1);
            M16(&wifi_ht40) = W(2);
        } else {
            M16(&wifi_ht20) = 190;
            M16(&wifi_ht40) = 410;
        }
        phy_init();
        phy_printf("%s %d %d\n", cmd, (int)phy_param[360], (int)phy_param[362]))
    DO("freq_stable_test",
        phy_printf("%s start\n", cmd);
        freq_stable_test();
        phy_printf("%s end\n", cmd))
    TWO("phy_set_cca_cnt", phy_set_cca_cnt(W(0), B(1)))
    DO("phy_get_cca_cnt",
        word result[2];
        phy_get_cca_cnt(result);
        phy_printf("%s %d %d\n", cmd, (int32_t)result[0], (int32_t)result[1]))
    DO("freq_rx_cal_en",
        int v = (uint8_t)W(0);
        M8(&freq_rx_cal_en) = v;
        phy_printf("%s %d\n", cmd, v))
    SAY("rxdc_cal_flag_test", rxdc_cal_flag_test())
    DO("rfrx_sat_cal",
        rfrx_sat_cal_init(H(0), H(1), H(2), B(3));
        phy_printf("%s 0x%x 0x%x 0x%x %d\n", cmd, W(0), W(1), W(2), I(3)))
    ONE("bt_target_set", bt_bb_target_set(H(0)))
    ONE("pbus_print", pbus_print(B(0)))
    DO("phy_ldo_debug",
        phy_internal_ldo_debug(B(0));
        phy_printf("%s 0x%x\n", cmd, W(0)))
    DO("sar2_en_test",
        phy_sar2_en_test(H(0));
        phy_printf("%s,%d\n", cmd, I(0)))
    SAY("rx_gain_check", phy_rx_gain_check(1))
    DO("io_adc_test",
        word io = W(0), pd = W(1), threshold = W(2);
        word value = adc1_atten3_vol_get_for_special_modult_test(io, (uint8_t)pd);
        phy_printf("%s: adc_io=%d, adc_chan=%d, pd=%d, adc_value=%d, thr=%d, %s\n",
                   cmd, (int32_t)io, (int32_t)io, (int)(uint8_t)pd,
                   (int32_t)value, (int32_t)threshold, value < threshold ? "pass" : "fail"))
    ONE("timer_intr_init", phy_timer_intr_init(W(0)))

    return 0u;
}
