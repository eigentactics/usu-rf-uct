#include <stdint.h>

/* The original returns with a0 unchanged. */
uint32_t phy_set_wifi_mode_only(uint32_t incoming_a0)
{
    return incoming_a0;
}
