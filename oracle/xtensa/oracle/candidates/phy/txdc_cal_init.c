/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void txdc_cal_v70(uint32_t entry);
typedef void (*force_fn)(uint32_t, uint32_t, uint32_t);

/* the retail body returns with a2 still holding the address of the last function it called through the table */
uint32_t txdc_cal_init(uint32_t base, uint32_t mode, uint32_t config, uint32_t enable)
{
    uint16_t m = (uint16_t)mode, c = (uint16_t)config;
    uint8_t on = (uint8_t)enable;
    uint32_t i;
    void (*last)(void);

    SLOT(0x1b0, void (*)(void))();
    SLOT(0x1c8, void (*)(uint32_t, uint32_t))(m, c);
    if (on != 0) {
        uint32_t read = SLOT(0x1ac, uint32_t (*)(uint32_t, uint32_t))(1, 1);

        SLOT(0x1a8, force_fn)(1, 1, (uint16_t)(read | 2));
    }
    for (i = 0; i != 5; i++) {
        uint32_t gain = SLOT(0xe0, uint32_t (*)(uint32_t))(i);

        SLOT(0x1a8, force_fn)(1, 2, gain);
        txdc_cal_v70(base + 8 * i);
    }
    SLOT(0x1c0, void (*)(uint32_t))(0);
    last = SLOT(0x1b4, void (*)(void));
    last();
    return (uint32_t)last;
}
