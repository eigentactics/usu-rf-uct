/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void ets_delay_us(uint32_t us);

/* the retail body returns whatever a2 last held: a value it wrote, a value it read, or a register address */
uint32_t ram_pbus_force_mode(uint32_t mode)
{
    uint32_t value;

    if ((uint8_t)mode != 0) {
        REG(0x6000610c) &= 0xf7ffffff;
        value = REG(0x60006104) | 1;
        REG(0x60006104) = value;
        return value;
    }
    REG(0x60006104) &= 0xfffffffe;
    REG(0x6000610c) |= 0x08000000;
    value = REG(0x6002600c);
    if ((value & 2) == 0) {
        return value;
    }
    ets_delay_us(1);
    REG(0x6001c02c) = (REG(0x6001c02c) & 0x00ffffff) | 0x32000000;
    REG(0x6001c02c) |= 0x00800000;
    ets_delay_us(2);
    REG(0x6001c02c) &= 0xff7fffff;
    return 0x6001c02c;
}
