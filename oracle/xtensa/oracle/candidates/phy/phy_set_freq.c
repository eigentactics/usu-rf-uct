/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern uint32_t set_rfpll_freq(uint32_t mode, uint32_t freq, int32_t offset, uint32_t *out);

uint32_t phy_set_freq(uint32_t freq, uint32_t offset)
{
    uint32_t scratch[4];

    set_rfpll_freq(phy_param[243], (uint16_t)freq, (int16_t)offset, scratch);
    return freq;
}
