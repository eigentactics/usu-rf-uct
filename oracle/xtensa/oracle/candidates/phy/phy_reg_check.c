/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern int phy_printf(const char *format, ...);
extern void coex_pti_print(void);
#define DUMP(text, base, limit) \
    for (offset = 0; offset != (limit); offset += 4) \
        phy_printf(text, offset, REG((base) + offset))

void phy_reg_check(void)
{
    uint32_t offset;

    DUMP("saradc 0x%x: 0x%x\n", 0x60008800, 280);
    DUMP("rtc 0x%x: 0x%x\n", 0x60008000, 344);
    DUMP("i2c_mst 0x%x: 0x%x\n", 0x6000e000, 376);
    DUMP("fe 0x%x: 0x%x\n", 0x60006000, 488);
    DUMP("apbsar 0x%x: 0x%x\n", 0x60040000, 124);
    DUMP("system 0x%x: 0x%x\n", 0x600c0000, 160);
    DUMP("apbctrl 0x%x: 0x%x\n", 0x60026000, 208);
    DUMP("btagc 0x%x: 0x%x\n", 0x60011800, 180);
    DUMP("btreg 0x%x: 0x%x\n", 0x60011000, 228);
    DUMP("agc 0x%x: 0x%x\n", 0x6001c000, 460);
    DUMP("bbreg 0x%x: 0x%x\n", 0x6001d000, 168);
    DUMP("bbtx 0x%x: 0x%x\n", 0x6001c400, 100);
    DUMP("brx 0x%x: 0x%x\n", 0x6001c800, 156);
    DUMP("nrx 0x%x: 0x%x\n", 0x6001cc00, 360);
    coex_pti_print();
}
