/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern void phy_version_print(void);
extern int phy_printf(const char *, ...);
extern void get_iq_value(int8_t *, uint16_t, int);
extern void get_dc_value(uint16_t *, uint32_t);

static uint16_t read_le16(unsigned offset)
{
    return (uint16_t)((uint32_t)phy_param[offset] |
                      ((uint32_t)phy_param[offset + 1] << 8));
}

static uint32_t read_le32(unsigned offset)
{
    return (uint32_t)phy_param[offset] |
           ((uint32_t)phy_param[offset + 1] << 8) |
           ((uint32_t)phy_param[offset + 2] << 16) |
           ((uint32_t)phy_param[offset + 3] << 24);
}

static const char pair_format[] = "%d, %d; ";
static const char quad_format[] = "%d, %d, %d, %d; ";
static const char newline[] = "\n";

static void print_iq(int8_t *iq, unsigned offset, int rx)
{
    get_iq_value(iq, read_le16(offset), rx);
    phy_printf(pair_format, (int)iq[0], (int)iq[1]);
}

static void print_txdc(unsigned offset, unsigned count)
{
    for (unsigned i = 0; i < count; ++i, offset += 8) {
        phy_printf(quad_format,
                   (int)read_le16(offset),
                   (int)read_le16(offset + 2),
                   (int)read_le16(offset + 4),
                   (int)read_le16(offset + 6));
    }
}

static void print_rxdc(uint16_t *dc, unsigned offset, unsigned count)
{
    for (unsigned i = 0; i < count; ++i, offset += 4) {
        get_dc_value(dc, read_le32(offset));
        phy_printf(pair_format, (int)dc[0], (int)dc[1]);
    }
}

uint32_t module_test_print(void)
{
    _Alignas(4) int8_t iq[2];
    _Alignas(4) uint16_t dc[2];

    phy_version_print();
    phy_printf("vdd33=%d;\n", (int)read_le16(514));

    phy_printf("TXIQ, ");
    print_iq(iq, 332, 0);
    print_iq(iq, 334, 0);
    phy_printf(newline);

    phy_printf("TXDC, ");
    print_txdc(292, 5);
    phy_printf(newline);

    phy_printf("BT_TXIQ, ");
    print_iq(iq, 384, 0);
    phy_printf(newline);

    phy_printf("BT_TXDC, ");
    print_txdc(386, 3);
    phy_printf(newline);

    phy_printf("RXIQ, ");
    print_iq(iq, 336, 1);
    print_iq(iq, 338, 1);
    phy_printf(newline);

    phy_printf("RXDC_RFRX_BT, ");
    print_rxdc(dc, 708, 9);
    phy_printf(newline);

    phy_printf("RXDC_RFRX_WIFI, ");
    print_rxdc(dc, 744, 8);
    phy_printf(newline);

    phy_printf("RXDC_RXBB_WIFI, ");
    print_rxdc(dc, 776, 4);
    phy_printf(newline);

    phy_printf("RXDC_CHAN_WIFI, ");
    print_rxdc(dc, 540, 42);
    return (uint32_t)phy_printf(newline);
}
