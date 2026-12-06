/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_param[];
#define PB ((uint8_t *)phy_param)
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef uint16_t __attribute__((may_alias)) half_t;
extern void txdc_cal_v70(uint8_t *table);

/* the retail body returns the flag constant when the calibration was done before, else the new flags word */
uint32_t bt_txdc_cal(void)
{
    uint32_t value;
    uint32_t i;

    if (phy_param[72] & 0x1000)
        return 0x1000;
    SLOT(0x1b0, void (*)(void))();
    SLOT(0x1c8, void (*)(uint32_t, uint32_t))(15, 32);
    value = SLOT(0x1ac, uint32_t (*)(uint32_t, uint32_t))(1, 1);
    SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(1, 1, (uint16_t)(value | 2));
    SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(4, 2, 24);
    value = SLOT(0x30, uint32_t (*)(uint32_t))(0);
    SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(1, 2, value);
    txdc_cal_v70(PB + 0x182);
    SLOT(0x1c0, void (*)(uint32_t))(0);
    SLOT(0x1b4, void (*)(void))();
    for (i = 0; i < 8; i++)
        ((half_t *)(PB + 394))[i] = 256;
    phy_param[72] |= 0x1000;
    return phy_param[72];
}
