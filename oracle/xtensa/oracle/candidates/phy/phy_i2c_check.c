/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern int phy_printf(const char *format, ...);
#define DUMP(text, block, host, count) \
    for (i = 0; i != (count); i++) \
        phy_printf(text, i, SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))(block, host, i))

void phy_i2c_check(void)
{
    uint32_t i;

    DUMP("i2c_bias %02d: 0x%x\n", 106, 0, 8);
    DUMP("i2c_bbpll %02d: 0x%x\n", 102, 0, 11);
    DUMP("i2c_rfrx %02d: 0x%x\n", 100, 1, 11);
    DUMP("i2c_txrf %02d: 0x%x\n", 107, 0, 12);
    DUMP("i2c_bbtop %02d: 0x%x\n", 103, 0, 57);
    DUMP("i2c_ckgen %02d: 0x%x\n", 101, 0, 9);
    DUMP("i2c_rfpll %02d: 0x%x\n", 98, 1, 13);
    DUMP("i2c_rfpll_sdm %02d: 0x%x\n", 99, 1, 6);
    DUMP("i2c_dig_reg %02d: 0x%x\n", 109, 0, 15);
    DUMP("i2c_ulp %02d: 0x%x\n", 97, 0, 9);
    DUMP("i2c_sar %02d: 0x%x\n", 105, 0, 8);
}
