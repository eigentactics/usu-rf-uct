/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern int phy_printf(const char *format, ...);
typedef uint32_t (*read_t)(uint32_t, uint32_t);

/* the retail body returns with a2 still holding the address of the last function it called through the table */
uint32_t pbus_print(uint32_t value)
{
    uint32_t a, b, c, d;
    read_t last;

    a = SLOT(0x1ac, read_t)(0, 1);
    b = SLOT(0x1ac, read_t)(0, 2);
    phy_printf("rfrx:0x%x,0x%x;", a, b);
    a = SLOT(0x1ac, read_t)(4, 1);
    b = SLOT(0x1ac, read_t)(5, 1);
    phy_printf("rftx:0x%x,0x%x;", a, b);
    a = SLOT(0x1ac, read_t)(1, 1);
    b = SLOT(0x1ac, read_t)(1, 2);
    phy_printf("bb:0x%x,0x%x;", a, b);
    a = SLOT(0x1ac, read_t)(2, 1);
    b = SLOT(0x1ac, read_t)(3, 1);
    c = SLOT(0x1ac, read_t)(2, 2);
    last = SLOT(0x1ac, read_t);
    d = last(3, 2);
    phy_printf("dco:%d,%d,%d,%d\n", a, b, c, d);
    (void)value;
    return (uint32_t)last;
}
