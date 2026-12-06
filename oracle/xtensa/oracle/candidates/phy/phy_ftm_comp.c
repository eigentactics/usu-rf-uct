/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * phy_ftm_comp (libphy.a phy_feature.o). */
#include <stdint.h>

extern uint8_t phy_param[];
extern uint32_t phy_internal_delay(void);

uint32_t phy_ftm_comp(void)
{
    uint16_t delay = (uint16_t)phy_internal_delay();
    uint8_t mode = phy_param[500];
    uint32_t comp;

    if (mode == 0) {
        comp = 253;
    } else if ((int8_t)mode == 1) {
        comp = 199;
    } else {
        comp = 151;
    }
    return (uint16_t)(comp + delay);
}
