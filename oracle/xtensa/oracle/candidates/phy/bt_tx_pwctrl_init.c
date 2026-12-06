/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_param[];
#define PB ((uint8_t *)phy_param)
typedef uint16_t __attribute__((may_alias)) half_t;
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void txcal_debuge_mode(void);
extern void tx_pwctrl_init_cal(uint32_t mode, uint8_t *a, uint8_t *b, uint8_t *c);
extern void txcal_work_mode(void);

void bt_tx_pwctrl_init(void)
{
    uint32_t r28, r29, r30, value;
    uint8_t index;

    if (phy_param[72] & 0x8000)
        return;
    r28 = SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))(103, 0, 28);
    r29 = SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))(103, 0, 29);
    r30 = SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))(103, 0, 30);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 28, 2);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 29, 2);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 30, 2);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 31, 2);
    txcal_debuge_mode();
    SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(5, 1, 31);
    SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(1, 2, 0);
    index = (uint8_t)SLOT(0x34, uint32_t (*)(uint32_t))(0);
    SLOT(0x1cc, void (*)(uint8_t *))(PB + 386 + 8 * (uint32_t)index);
    SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(4, 2, 24);
    value = SLOT(0x1ac, uint32_t (*)(uint32_t, uint32_t))(1, 1);
    SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(1, 1, (uint16_t)(value | 2));
    if ((PB[516] & 240) != 16)
        tx_pwctrl_init_cal(1, PB + 0x179, PB + 0x17c, PB + 0x176);
    *(half_t *)(PB + 382) = 0;
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 28, r28);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 29, r29);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 30, r30);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 31, r30);
    txcal_work_mode();
    phy_param[72] |= 0x8000;
}
