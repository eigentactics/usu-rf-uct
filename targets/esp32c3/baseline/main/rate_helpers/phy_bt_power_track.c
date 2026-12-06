#include <stdint.h>
#include "phy/phy_param.h"

uint32_t phy_bt_power_track(uint32_t value)
{
    phy_param.bt_power_track = (uint8_t)value;
    return value;
}
