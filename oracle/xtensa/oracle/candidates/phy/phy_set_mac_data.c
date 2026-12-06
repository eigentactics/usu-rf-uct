/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a phy_init.o .text.phy_set_mac_data. */
#include <stdint.h>

void phy_set_mac_data(uint32_t addr, uint32_t data)
{
    uint8_t *out = (uint8_t *)addr;
    uint32_t shift;

    for (shift = 0; shift < 32; shift += 8) {
        *out++ = (uint8_t)(data >> shift);
    }
}
