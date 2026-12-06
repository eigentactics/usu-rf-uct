/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_reg.o .iram1 (ram_wifi_tx_dig_gain_reg). */
#include <stdint.h>

#define REG(addr) (*(volatile uint32_t *)(addr))

/* Pack a 14-byte digital TX gain table into four registers; the last word repeats byte 13. */
void ram_wifi_tx_dig_gain_reg(uint32_t a0)
{
    const uint8_t *g = (const uint8_t *)a0;
    int8_t b13;

    REG(0x60006024u) = ((uint32_t)g[3] << 24) | ((uint32_t)g[2] << 16) | ((uint32_t)g[1] << 8) | g[0];
    REG(0x60006028u) = ((uint32_t)g[7] << 24) | ((uint32_t)g[6] << 16) | ((uint32_t)g[5] << 8) | g[4];
    REG(0x6000602cu) = ((uint32_t)g[11] << 24) | ((uint32_t)g[10] << 16) | ((uint32_t)g[9] << 8) | g[8];
    b13 = (int8_t)g[13];
    REG(0x60006030u) = (g[12] | ((uint32_t)(int32_t)b13 << 24) | ((uint32_t)(uint8_t)b13 << 16))
                       | (((uint32_t)(int32_t)b13 << 8) & 0xffffu);
}
