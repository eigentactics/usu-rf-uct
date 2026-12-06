/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_param[];
#define PB ((uint8_t *)phy_param)
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void rfcal_txiq(uint32_t mode, uint8_t *a, uint8_t *b, uint32_t count, int32_t gain, uint32_t flag);

/* the retail body returns the flag bit when the calibration was done before, else 0 */
uint32_t bt_txiq_cal(void)
{
    uint32_t done = phy_param[72] & 0x800;
    uint32_t r28, r29;

    if (done)
        return done;
    r28 = SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))(103, 0, 28);
    r29 = SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))(103, 0, 29);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 28, 0);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 29, 0);
    rfcal_txiq(0, PB + 0x182, PB + 0x180, 32, (int8_t)PB[216], 1);
    phy_param[72] |= 0x800;
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 28, r28);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 29, r29);
    return 0;
}
