/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_param[];
extern void set_rx_gain_table(uint32_t table, uint32_t arg);

uint32_t rx_blocking_set(uint32_t arg)
{
    phy_param[72] &= 0xfffdfdbf;
    set_rx_gain_table(0x985, (uint8_t)arg);
    return arg;
}
