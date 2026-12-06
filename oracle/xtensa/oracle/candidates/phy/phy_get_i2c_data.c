/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_i2c.o .text.phy_get_i2c_data. */
#include <stdint.h>

extern uint8_t phy_param[];

void phy_get_i2c_data(void)
{
    int alt = phy_param[525] == 1;

    phy_param[189] = 27;
    phy_param[190] = 119;
    phy_param[191] = alt ? 7 : 8;
    phy_param[193] = 10;
    phy_param[196] = 10;
    phy_param[197] = 116;
    phy_param[198] = 5;
    phy_param[199] = 127;
    phy_param[200] = 0;
    phy_param[201] = 0xf0;
    phy_param[202] = 2;
    phy_param[203] = 63;
    phy_param[204] = 0xa8;
    phy_param[205] = 0xf3;
    phy_param[206] = 0x94;
    phy_param[192] = alt ? 148 : 164;
    phy_param[207] = 68;
    phy_param[194] = 8;
    phy_param[195] = 95;
    phy_param[208] = 38;
}
