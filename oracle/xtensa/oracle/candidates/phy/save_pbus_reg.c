/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint32_t phy_param[];

void save_pbus_reg(void)
{
    int i;

    for (i = 0; i < 6; i++) {
        phy_param[171 + i] = REG(0x600060e0 + 4 * i);
    }
}
