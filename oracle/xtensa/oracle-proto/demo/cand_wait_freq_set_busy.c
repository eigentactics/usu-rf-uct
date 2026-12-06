#include <stdint.h>
#define REG(a) (*(volatile uint32_t *)(a))
extern void phy_freq_module_resetn(void);
extern int phy_printf(const char *fmt, ...);
uint32_t wait_freq_set_busy(void)
{
    uint32_t start = REG(0x60035000);
    uint32_t waited = 0;
    while ((int32_t)REG(0x6000e168) < 0) {
        waited = 1;
        if (REG(0x60035000) - start > 1000) {
            phy_freq_module_resetn();
            phy_printf("phy wait timeout\n");
            break;
        }
    }
    return waited;
}
