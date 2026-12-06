#include <stdint.h>

extern void hal_coex_set_wait_time(uint32_t first, uint32_t second);

void hal_set_extern_pti(uint32_t f1, uint32_t f2, uint32_t f0,
                        uint32_t f6, uint32_t f5, uint32_t f4)
{
    volatile uint32_t *const pti = (volatile uint32_t *)(uintptr_t)0x60035120u;

    hal_coex_set_wait_time(2, 2);
    *pti &= ~(0xfu << 12);
    *pti = (*pti & ~(0xfu << 8)) | ((f2 & 0xfu) << 8);
    *pti = (*pti & ~(0xfu << 4)) | ((f1 & 0xfu) << 4);
    *pti = (*pti & ~0xfu) | (f0 & 0xfu);
    *pti = (*pti & ~(0xfu << 24)) | ((f6 & 0xfu) << 24);
    *pti = (*pti & ~(0xfu << 20)) | ((f5 & 0xfu) << 20);
    *pti = (*pti & ~(0xfu << 16)) | ((f4 & 0xfu) << 16);
}
