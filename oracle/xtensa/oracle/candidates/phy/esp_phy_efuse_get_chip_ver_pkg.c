/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t esp_phy_efuse_get_chip_ver_pkg(void)
{
    return (REG(0x60007050) >> 21) & 7;
}
