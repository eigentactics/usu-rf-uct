#include <stdint.h>
#include "phy/phy_param.h"

/* The original clears param_flag bit 5 and returns with a0 unchanged. */
uint32_t phy_init_flag(uint32_t incoming_a0)
{
    phy_param.param_flag &= ~UINT32_C(0x20);
    return incoming_a0;
}
