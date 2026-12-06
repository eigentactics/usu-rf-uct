#include <stdint.h>
#include "phy/phy_param.h"

uint32_t phy_get_txpwr_param(uint32_t a0, uint32_t a1,
                             uint32_t a2, uint32_t a3)
{
    uint8_t *out = (uint8_t *)(uintptr_t)a3;
    uint8_t *zeros = (uint8_t *)(uintptr_t)a1;

    (void)a2;

    out[0] = phy_param.wifi_pwctrl_atten[0];
    out[1] = phy_param.wifi_pwctrl_atten[1];
    out[2] = phy_param.wifi_pwctrl_atten[2];
    zeros[0] = 0;
    zeros[1] = 0;

    return a0;
}
