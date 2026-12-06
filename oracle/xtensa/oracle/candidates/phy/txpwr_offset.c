/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * txpwr_offset (libphy.a phy_track.o). */
#include <stdint.h>

extern uint32_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint32_t phy_get_vdd33(void);
typedef int32_t (*to_db_fn)(uint32_t, uint32_t);

void txpwr_offset(void)
{
    uint32_t vdd;
    uint8_t offset = 0;

    if ((phy_param[0x120 / 4] & 0x400000) != 0) {
        return;
    }
    vdd = phy_get_vdd33();
    if (vdd <= 0xce3) {
        int32_t now = SLOT(0x104, to_db_fn)(vdd, 3);
        int32_t ref = SLOT(0x104, to_db_fn)(0xce4, 3);
        int32_t scaled = (int32_t)(int8_t)(uint8_t)((uint32_t)(now - ref) << 1) + 2;
        offset = (uint8_t)((uint32_t)scaled >> 2);
    }
    phy_param[0x200 / 4] = (vdd << 16) | ((uint32_t)offset << 8);
    phy_param[0x120 / 4] |= 0x400000;
}
