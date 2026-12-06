/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint8_t phy_param[];
extern void phy_set_most_tpw(int32_t power);

void chan14_mic_cfg(uint32_t mode)
{
    uint32_t value = REG(0x6001c400);
    int8_t power;

    if ((uint8_t)mode == 1) {
        REG(0x6001c400) = (value & 0xffff9fff) | 0x2000;
        power = (int8_t)phy_param[228];
    } else {
        REG(0x6001c400) = value | 0x6000;
        power = (int8_t)phy_param[152];
    }
    phy_set_most_tpw(power);
}
