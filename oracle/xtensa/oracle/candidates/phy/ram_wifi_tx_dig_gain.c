/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a .iram1 ram_wifi_tx_dig_gain. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void ram_wifi_tx_dig_gain_reg(uint8_t *gain);

uint32_t ram_wifi_tx_dig_gain(uint32_t address)
{
    const uint8_t *in = (const uint8_t *)address;
    uint8_t gain[14];
    int i;

    for (i = 0; i < 14; i++) {
        gain[i] = (uint8_t)(in[i] + phy_param[i]);
    }
    gain[0] += 3;
    gain[1] += 3;
    for (i = 10; i < 14; i++) {
        gain[i] += 3;
    }
    ram_wifi_tx_dig_gain_reg(gain);
    return address;
}
