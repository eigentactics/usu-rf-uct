#include <stdint.h>

extern int coex_core_pti_get(uint32_t event, uint8_t *pti);

int coex_pti_get(uint32_t event, uint8_t *pti)
{
    return coex_core_pti_get(event, pti);
}
