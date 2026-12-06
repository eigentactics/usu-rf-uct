/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void rom_phy_freq_mem_backup(uint32_t backup_en, uint32_t *mem);

void phy_freq_mem_backup(uint32_t backup_en, uint32_t *mem)
{
    rom_phy_freq_mem_backup((uint8_t)backup_en, mem);
}
