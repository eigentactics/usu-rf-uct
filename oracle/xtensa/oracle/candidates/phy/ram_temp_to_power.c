/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_tsens.o .text.ram_temp_to_power. */
#include <stdint.h>

uint32_t ram_temp_to_power(uint32_t a, uint32_t b, uint32_t mode)
{
    int32_t delta = (int16_t)(a - b);
    int32_t power;

    (void)mode;
    if (delta >= 1)
        return (uint8_t)(delta / 5);
    power = delta / 4;
    if ((int8_t)power < -12)
        power -= 1;
    return (uint8_t)power;
}
