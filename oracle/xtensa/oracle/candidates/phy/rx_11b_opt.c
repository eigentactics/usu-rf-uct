/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void rx_agc_reg_opt(void);

void rx_11b_opt(uint32_t enable)
{
    uint32_t low;

    if ((uint8_t)enable) {
        REG(0x6001c044) |= 0x003f0000;
        REG(0x6001c044) = (REG(0x6001c044) & 0xffffc0ff) | 0x00002100;
        REG(0x6001c124) = (REG(0x6001c124) & 0xffff03ff) | 0x00008400;
        REG(0x6001c124) = (REG(0x6001c124) & 0xfffffff0) | 3;
        REG(0x6001c804) = (REG(0x6001c804) & 0xffff0fff) | 0x00009000;
        low = 482;
    } else {
        REG(0x6001c044) = (REG(0x6001c044) & 0xffc0ffff) | 0x003e0000;
        REG(0x6001c044) = (REG(0x6001c044) & 0xffffc0ff) | 0x00001800;
        REG(0x6001c124) = (REG(0x6001c124) & 0xffff03ff) | 0x00006000;
        REG(0x6001c124) = (REG(0x6001c124) & 0xfffffff0) | 4;
        REG(0x6001c804) = (REG(0x6001c804) & 0xffff0fff) | 0x00006000;
        low = 456;
    }
    REG(0x6001c104) = (REG(0x6001c104) & 0xfffffe00) | low;
    REG(0x60026010) |= 0x00020000;
    rx_agc_reg_opt();
}
