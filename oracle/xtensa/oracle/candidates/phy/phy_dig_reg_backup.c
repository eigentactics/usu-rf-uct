/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t rom_phy_dig_reg_backup(uint32_t backup_en, uint32_t *mem);

uint32_t phy_dig_reg_backup(uint32_t backup_en, uint32_t *mem)
{
    return rom_phy_dig_reg_backup((uint8_t)backup_en, mem);
}
