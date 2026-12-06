/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern uint32_t esp_phy_efuse_get_chip_ver_pkg(void);

void get_chip_version(void)
{
    phy_param[525] = (uint8_t)esp_phy_efuse_get_chip_ver_pkg();
}
