/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_param[];
extern void txcal_debuge_mode(void);
extern void pwdet_ref_code(uint32_t input);
extern void txcal_work_mode(void);

/* the retail body returns the flag constant when the calibration was done before, else the new flags word */
uint32_t pwdet_code_cal(void)
{
    if (phy_param[72] & 0x01000000)
        return 0x01000000;
    txcal_debuge_mode();
    pwdet_ref_code(80);
    txcal_work_mode();
    phy_param[72] |= 0x01000000;
    return phy_param[72];
}
