/* Written by a Claude subagent (writer batch 0) from the pinned ESP32-S3 retail disassembly
 * of libphy.a get_phy_version_str. */
#include <stdint.h>

extern char phy_version_str[];
extern uint32_t phy_get_rf_cal_version(void);
extern int sprintf(char *str, const char *format, ...);

char *get_phy_version_str(void)
{
    uint32_t version = phy_get_rf_cal_version();

    sprintf(phy_version_str, "%d,%s,%s,%s", version, "87e8c20e", "Apr 13 2026", "18:51:10");
    return phy_version_str;
}
