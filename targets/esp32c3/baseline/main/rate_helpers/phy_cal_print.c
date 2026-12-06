/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

/*
 * Byte view bound to the same symbol: the printer reads every field
 * bytewise, as the retail body does.
 */
extern uint8_t phy_param_raw[sizeof(struct phy_param)] __asm__("phy_param");
#define OFF(member) offsetof(struct phy_param, member)
extern uint32_t phy_version_print(void);
extern uint32_t rom1_tsens_temp_read(uint8_t);
extern int32_t read_hw_noisefloor(void);
extern void get_iq_value(int8_t *, uint16_t, uint8_t);
extern void ram1_wifi_set_tx_gain(uint8_t, uint8_t);
extern uint32_t phy_tx_gain_print(void);

static uint16_t param_u16(unsigned offset)
{
    return (uint16_t)((uint32_t)phy_param_raw[offset] |
                      ((uint32_t)phy_param_raw[offset + 1] << 8));
}

static uint32_t param_u32(unsigned offset)
{
    return (uint32_t)param_u16(offset) |
           ((uint32_t)param_u16(offset + 2) << 16);
}

static int param_s8(unsigned offset)
{
    int value = phy_param_raw[offset];
    return value < 0x80 ? value : value - 0x100;
}

static int param_s16(unsigned offset)
{
    int value = param_u16(offset);
    return value < 0x8000 ? value : value - 0x10000;
}

static void print_iq(int8_t *iq, unsigned offset, uint8_t mode)
{
    get_iq_value(iq, param_u16(offset), mode);
    phy_printf("%d, %d; ", iq[0], iq[1]);
}

static void print_txdc(unsigned offset, unsigned count)
{
    for (unsigned i = 0; i < count; ++i, offset += 8) {
        phy_printf("%d, %d, %d, %d; ",
                   param_u16(offset), param_u16(offset + 2),
                   param_u16(offset + 4), param_u16(offset + 6));
    }
    phy_printf("\n");
}

static void print_rxdc(unsigned offset, unsigned count)
{
    for (unsigned i = 0; i < count; ++i, offset += 4) {
        uint32_t value = param_u32(offset);
        phy_printf("%d, %d; ", (int)(value >> 16), (int)(value & 0xffffu));
    }
    phy_printf("\n");
}

static void print_atten(const char *label, unsigned offset)
{
    phy_printf(label);
    for (unsigned i = 0; i < 3; ++i)
        phy_printf("%d, ", param_s8(offset + i));
    phy_printf("\n");
}

uint32_t phy_cal_print(void)
{
    _Alignas(4) int8_t iq[2];
    static const char *const cct_labels[] = {
        "CCT_LOAD, ", "CCT_STG1, ", "CCT_STG2, "
    };

    uint8_t tsens_arg = (uint8_t)phy_version_print();
    /* The word at 0x200 holds temp_offset (byte 1) and vdd33 (bytes 2-3). */
    uint32_t saved_temp = param_u32(OFF(temp_offset) - 1);
    (void)rom1_tsens_temp_read(tsens_arg);

    phy_printf("param_flag: 0x%x\n", (unsigned int)param_u32(OFF(param_flag)));
    int offset = (int)((saved_temp >> 8) & 0xffu);
    if (offset >= 0x80)
        offset -= 0x100;
    phy_printf("vdd33=%d, temp_code=%d, offset=%d, temp_code_init=%d\n",
               (int)(saved_temp >> 16), param_s16(OFF(temp_code)), offset, param_s16(OFF(temp_code_init)));
    phy_printf("rc_dout, %d; wifi: %d, %d, %d, %d, bt: %d, %d, %d, %d\n",
               phy_param_raw[OFF(rc_dout)],
               phy_param_raw[OFF(rc_wifi[0])], phy_param_raw[OFF(rc_wifi[1])],
               phy_param_raw[OFF(rc_wifi[2])], phy_param_raw[OFF(rc_wifi[3])],
               phy_param_raw[OFF(rc_bt[0])], phy_param_raw[OFF(rc_bt[1])],
               phy_param_raw[OFF(rc_bt[2])], phy_param_raw[OFF(rc_bt[3])]);

    phy_printf("RX_NOISEFLOOR,");
    for (unsigned i = 0; i < 3; ++i)
        phy_printf("%d,", read_hw_noisefloor());
    phy_printf("\n");

    for (unsigned i = 0; i < 3; ++i) {
        phy_printf(cct_labels[i]);
        phy_printf("%d, ", phy_param_raw[OFF(cct[0]) + i]);
        phy_printf("%d, ", phy_param_raw[OFF(cct[1]) + i]);
        phy_printf("%d, ", phy_param_raw[OFF(cct[2]) + i]);
        phy_printf("\n");
    }

    phy_printf("wifi_cal_power, %d\n", param_s8(OFF(wifi_cal_power)));
    print_atten("wifi_cal_atten, ", OFF(wifi_cal_atten));
    print_atten("wifi_pwctrl_atten, ", OFF(wifi_pwctrl_atten));

    phy_printf("TXIQ, ");
    print_iq(iq, OFF(txiq[0]), 0);
    print_iq(iq, OFF(txiq[1]), 0);
    phy_printf("\n");

    phy_printf("LB_TXIQ, ");
    print_iq(iq, OFF(lb_txiq), 0);
    phy_printf("\n");

    phy_printf("TXDC, ");
    print_txdc(OFF(txdc), 5);

    phy_printf("bt_cal_power, %d\n", param_s8(OFF(bt_cal_power)));
    print_atten("bt_cal_atten, ", OFF(bt_cal_atten));
    print_atten("bt_pwctrl_atten, ", OFF(bt_pwctrl_atten));

    phy_printf("BT_TXIQ, ");
    print_iq(iq, OFF(bt_txiq), 0);
    phy_printf("\n");

    phy_printf("BT_TXDC, ");
    print_txdc(OFF(bt_txdc), 3);

    phy_printf("RXIQ, ");
    print_iq(iq, OFF(rxiq[0]), 1);
    print_iq(iq, OFF(rxiq[1]), 1);
    phy_printf("\n");

    phy_printf("RXDC_RFRX_BT, ");
    print_rxdc(OFF(rxdc_rfrx_bt), 9);

    phy_printf("RXDC_RFRX_WIFI, ");
    print_rxdc(OFF(rxdc_rfrx_wifi), 8);

    phy_printf("RXDC_RXBB_WIFI, ");
    print_rxdc(OFF(rxdc_rxbb_wifi), 4);

    phy_printf("RXDC_CHAN_WIFI, ");
    print_rxdc(OFF(rxdc_chan_wifi), 42);

    ram1_wifi_set_tx_gain(phy_param_raw[OFF(channel)], 0);
    phy_printf("sar_dc_code=%d, sar_ref_code=%d\n",
               param_u16(OFF(sar_dc_code)), param_u16(OFF(sar_ref_code)));
    phy_printf("ulp_code_init=%d, %d\n", phy_param_raw[OFF(ulp_code_init)],
               phy_param_raw[OFF(ulp_code_set)]);
    phy_printf("rx_delta=%d, rx_sat=%d\n", param_s8(OFF(rx_delta)),
               phy_param_raw[OFF(rx_sat)]);

    return phy_tx_gain_print();
}
