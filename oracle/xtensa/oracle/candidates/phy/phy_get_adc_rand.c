/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint32_t phy_param[];
extern void set_adc_rand(uint32_t enable);

void phy_get_adc_rand(uint32_t enable)
{
    uint8_t on = (uint8_t)enable;

    if (on != 0) {
        phy_param[58] = REG(0x60008034);
    }
    set_adc_rand(on);
    if (on == 0) {
        REG(0x60008034) = phy_param[58];
    }
}
