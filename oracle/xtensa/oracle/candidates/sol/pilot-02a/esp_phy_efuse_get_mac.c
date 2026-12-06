#include <stdint.h>

void esp_phy_efuse_get_mac(uint32_t a0)
{
    uint32_t *mac = (uint32_t *)(uintptr_t)a0;

    mac[0] = *(const volatile uint32_t *)(uintptr_t)0x60007044u;
    mac[1] = *(const volatile uint32_t *)(uintptr_t)0x60007048u;
}
