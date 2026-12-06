/* Written by a Claude subagent (s3-lane writer batch A) from the ESP32-S3 retail disassembly of
 * libphy.a phy_track.o .text.ram_tx_pwctrl_background. */
#include <stdint.h>

/* external function, prototype not recovered: rfpll_cap_track */
extern void rfpll_cap_track(uint8_t cap);
/* external storage, type not recovered: g_phyFuns */
extern uintptr_t *g_phyFuns;
/* external storage, type not recovered: phy_param */
extern uint8_t phy_param[] __attribute__((aligned(4)));

typedef uint32_t (*phyfn_v_t)(void);
typedef void (*phyfn_u_t)(uint32_t);
typedef void (*phyfn_uu_t)(uint32_t, uint32_t);

#define PHYFUN(off, type) ((type)g_phyFuns[(off) / 4])

void ram_tx_pwctrl_background(uint32_t a0, uint32_t a1)
{
    uint32_t p0 = a0 & 0xffu;
    uint32_t p1 = a1 & 0xffu;
    uint32_t saved = PHYFUN(0x160, phyfn_v_t)();

    if ((*(const uint32_t *)(phy_param + 0x2a0) & 0xffff0000u) == 0) {
        PHYFUN(0x258, phyfn_v_t)();
        PHYFUN(0x28c, phyfn_uu_t)(p0, p1);
        if (phy_param[156] != 0)
            rfpll_cap_track(phy_param[155]);
    }

    PHYFUN(0x164, phyfn_u_t)(saved);
}
