/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * rom_phy_xpd_rf (libphy.a phy_init.o, .iram1).  The retail body leaves the g_phyFuns+0x164 slot
 * pointer it last called in a2, so that pointer is the return value. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*restore_fn)(uint32_t);

uint32_t rom_phy_xpd_rf(void)
{
    uint32_t saved;
    restore_fn restore;

    saved = SLOT(0x160, uint32_t (*)(void))();
    SLOT(0x0, void (*)(void))();
    REG(0x6002600c) &= 0xfffffffd;
    SLOT(0x1b0, void (*)(void))();
    SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(1, 1, 0);
    SLOT(0x1b4, void (*)(void))();
    REG(0x60008034) &= 0x27ffffff;
    REG(0x600061c0) = (REG(0x600061c0) & 0xffff0000) | 0x5555;
    restore = SLOT(0x164, restore_fn);
    restore(saved);
    return (uint32_t)(uintptr_t)restore;
}
