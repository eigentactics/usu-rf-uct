/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_get_rf_cal_version(void);
extern int phy_printf(const char *format, ...);

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t phy_version_print(uint32_t a)
{
    phy_printf("phy_version: %d, %s, %s, %s\n", phy_get_rf_cal_version(), "87e8c20e", "Apr 13 2026", "18:51:10");
    return a;
}
