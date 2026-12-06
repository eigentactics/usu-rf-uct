/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void stop_tx_tone(uint32_t mode);

/* the retail body returns with a2 still holding the address of the last function it called through the table */
uint32_t txcal_work_mode(void)
{
    void (*last)(void);

    stop_tx_tone(1);
    SLOT(0x44, void (*)(uint32_t))(0);
    SLOT(0x1c0, void (*)(uint32_t))(0);
    last = SLOT(0x1b4, void (*)(void));
    last();
    return (uint32_t)last;
}
