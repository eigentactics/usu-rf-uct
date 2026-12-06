/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern uint32_t tsens_dac_cal_new(int32_t range, uint32_t dac);

uint32_t phy_set_tsens_range(uint32_t range)
{
    return tsens_dac_cal_new((int16_t)range, phy_param[170]);
}
