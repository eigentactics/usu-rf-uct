#include <stdint.h>

extern uint32_t wait_freq_set_busy(void);

uint32_t phy_wait_freq_hw_hop_done(void)
{
    return wait_freq_set_busy();
}
