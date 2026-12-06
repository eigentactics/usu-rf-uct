/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint32_t phy_param[];

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t ram_set_pbus_reg(uint32_t a)
{
    int i;

    for (i = 0; i < 6; i++) {
        REG(0x600060e0 + 4 * i) = phy_param[171 + i];
    }
    return a;
}
