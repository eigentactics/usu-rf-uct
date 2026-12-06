#include <stdint.h>

/* The original returns with a0 unchanged. */
__attribute__((weak))
uint32_t phy_set_pwdet_power(uint32_t incoming_a0)
{
    return incoming_a0;
}
