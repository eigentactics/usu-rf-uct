#include <stdint.h>

extern uint32_t coex_env[4];

uint32_t coex_core_status_get(void)
{
    return coex_env[1];
}
