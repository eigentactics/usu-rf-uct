/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*mask_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

/* the retail body returns with a2 still holding the address of the last function it called through the table */
uint32_t restart_cal(void)
{
    mask_fn last;

    SLOT(0x198, mask_fn)(98, 1, 0, 6, 6, 1);
    SLOT(0x198, mask_fn)(98, 1, 0, 5, 5, 0);
    SLOT(0x198, mask_fn)(98, 1, 0, 5, 5, 1);
    last = SLOT(0x198, mask_fn);
    last(98, 1, 0, 6, 6, 0);
    return (uint32_t)last;
}
