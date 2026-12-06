#include <stdint.h>

/* The original returns with a0 unchanged. */
__attribute__((weak, section(".iram1")))
uint32_t phy_i2c_enter_critical(uint32_t incoming_a0)
{
    return incoming_a0;
}
