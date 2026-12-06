#include <stdint.h>

/* The original returns with a0 unchanged. */
uint32_t get_pll_ref_code(uint32_t incoming_a0)
{
    return incoming_a0;
}
