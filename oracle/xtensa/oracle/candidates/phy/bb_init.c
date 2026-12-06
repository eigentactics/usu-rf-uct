/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_init.o .text.bb_init. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern void **g_phyFuns;
extern void phy_set_pwdet_power(uint32_t en);
extern void set_pbus_mem(void);
extern void tx_gain_set(void);
extern void txdc_cal_init(uint8_t *buf, uint32_t a, uint32_t b, uint32_t c);
extern void pwdet_code_cal(void);
extern void tx_cap_init(void);
extern void freq_i2c_data_write(void);
extern void txpwr_offset(uint32_t a);
extern void tx_pwctrl_init(uint32_t a);
extern void txiq_cal_init(void);
extern void bt_tx_gain_init(void);
extern void phy_rx_table_init(void);
extern void rfrx_sat_rst(uint32_t a);
extern void phy_check_rx_sat(void);
extern void set_rx_gain_table(uint32_t a, uint32_t b);
extern void rx_11b_opt(uint32_t a);
extern void phy_set_tx_seed(uint32_t seed);
extern void phy_2448m_spur_pwr(uint32_t a);
extern void chip_v7_set_chan(uint32_t chan, uint32_t b);
extern void phy_wifi_enable_set(uint32_t a);
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*void_fn)(void);

#define PHY_PARAM_WORD(off) (*(uint32_t *)(phy_param + (off)))
#define PHY_PARAM_HALF(off) (*(int16_t *)(phy_param + (off)))

void bb_init(void)
{
    phy_set_pwdet_power(1);
    if (!(PHY_PARAM_WORD(0x120) & 0x00010000)) {
        set_pbus_mem();
        PHY_PARAM_WORD(0x120) |= 0x00010000;
    }
    tx_gain_set();
    if (!(PHY_PARAM_WORD(0x120) & 0x00080000)) {
        /* the retail call leaves a13 holding the (zero) tested flag bit */
        txdc_cal_init(phy_param + 0x124, 15, 32, PHY_PARAM_WORD(0x120) & 0x00080000);
        PHY_PARAM_WORD(0x120) |= 0x00080000;
    }
    pwdet_code_cal();
    tx_cap_init();
    freq_i2c_data_write();
    txpwr_offset(0);
    tx_pwctrl_init(0);
    txiq_cal_init();
    SLOT(0x110, void_fn)();
    bt_tx_gain_init();
    SLOT(0x258, void_fn)();
    phy_rx_table_init();
    rfrx_sat_rst(0);
    phy_check_rx_sat();
    set_rx_gain_table(0x985, 0);
    rfrx_sat_rst(1);
    SLOT(0x248, void_fn)();
    rx_11b_opt(1);
    phy_set_tx_seed(phy_param[0x2d9] != 0 ? 76 : 37);
    SLOT(0x4, void_fn)();
    phy_2448m_spur_pwr(0);
    PHY_PARAM_HALF(0x164) = -384;
    PHY_PARAM_HALF(0x1f8) = -384;
    chip_v7_set_chan(11, 0);
    phy_set_pwdet_power(0);
    if (phy_param[0x2a7] != 0)
        phy_wifi_enable_set(0);
}
