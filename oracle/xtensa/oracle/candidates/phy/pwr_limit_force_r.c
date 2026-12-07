/* Written by a Claude subagent (s3-lane writer batch C, compared result) from the ESP32-S3 retail disassembly of
 * libphy.a phy_init.o .text.pwr_limit_force. */
#include <stdint.h>
#include <string.h>

/* result: compared: a2 is written for the return (last write at +0x20, +0x44 reaches a return unread), although every pinned caller discards a10 (2 call(s)); note: the body writes a2 immediately before a return */
/* external function, prototype not recovered: memcpy */
/* external storage, type not recovered: phy_param */
extern uint8_t phy_param[];
extern uint8_t rodata[];   /* retail static storage: .rodata (rodata, 36 bytes) */

uint32_t pwr_limit_force(uint32_t a0)
{
    uint8_t table_b[14];  /* at sp + 0: rodata + 14 */
    uint8_t table_a[14];  /* at sp + 14: rodata + 0 */
    uint8_t *out = (uint8_t *)a0;
    int i;

    memcpy(table_a, rodata, 14);
    memcpy(table_b, rodata + 14, 14);

    out += 2;
    for (i = 0; i < 14; i++) {
        uint8_t v;
        if (phy_param[0x20d] == 1)
            v = table_b[i];
        else
            v = table_a[i];
        *out = v;
        out++;
    }
    return (uint32_t)out;
}
