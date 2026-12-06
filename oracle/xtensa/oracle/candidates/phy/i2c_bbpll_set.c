/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*mask_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*read_fn)(uint32_t, uint32_t, uint32_t);

/* the retail body returns with a2 still holding the address of the last function it called through the table */
uint32_t i2c_bbpll_set(void)
{
    read_fn last;

    SLOT(0x198, mask_fn)(102, 0, 9, 3, 2, 3);
    SLOT(0x198, mask_fn)(102, 0, 9, 5, 4, 2);
    SLOT(0x198, mask_fn)(102, 0, 10, 1, 0, 1);
    phy_param[209] = (uint8_t)SLOT(0x188, read_fn)(102, 0, 9);
    phy_param[210] = (uint8_t)SLOT(0x188, read_fn)(102, 0, 10);
    if (phy_param[678] == 0) {
        SLOT(0x198, mask_fn)(102, 0, 5, 7, 7, 0);
    }
    last = SLOT(0x188, read_fn);
    phy_param[673] = (uint8_t)last(102, 0, 5);
    return (uint32_t)last;
}
