/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a phy_init.o .text.phy_get_mac_addr. */
#include <stdint.h>

extern void esp_phy_efuse_get_mac(uint8_t *mac);

void phy_get_mac_addr(uint32_t addr)
{
    uint8_t *out = (uint8_t *)addr;
    union {
        uint8_t b[8];
        struct {
            uint32_t lo;
            uint16_t hi;
        } w;
    } mac;

    mac.w.lo = 0;
    mac.w.hi = 0;
    esp_phy_efuse_get_mac(mac.b);
    out[0] = mac.b[5];
    out[1] = mac.b[4];
    out[2] = mac.b[3];
    out[3] = mac.b[2];
    out[4] = mac.b[1];
    out[5] = mac.b[0];
}
