/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void phy_set_tsens_power(uint32_t on);

void phy_xpd_tsens(void)
{
    if (phy_param[674] == 0) {
        phy_set_tsens_power(0);
    }
    phy_param[674] = 1;
}
