/* Written by a Claude subagent (s3-lane writer batch B) from the ESP32-S3 retail disassembly of
 * libphy.a phy_tsens.o .text.phy_get_tsens_value. */
#include <stdint.h>

/* external function, prototype not recovered: ram_tsens_temp_read_new */
extern uint32_t ram_tsens_temp_read_new(void);

uint32_t phy_get_tsens_value(void)
{
    return ram_tsens_temp_read_new();
}
