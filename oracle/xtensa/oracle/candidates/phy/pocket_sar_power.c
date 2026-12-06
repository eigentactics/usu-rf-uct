/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_track.o .text.pocket_sar_power. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void get_sar_sig_ref(uint32_t code, uint16_t *sig, int16_t *ref);

typedef void (*read_fn)(uint16_t *);
typedef int32_t (*db_fn)(int32_t, uint32_t);

/* slot 0x124 fills a 16-bit array on the stack; its second halfword feeds get_sar_sig_ref, and the two
 * values that returns are converted by slot 0x104.  Channels 8 and above add 8. */
uint32_t pocket_sar_power(uint32_t channel)
{
    struct {
        uint16_t codes[8];
        int16_t ref;
        uint16_t sig;
    } f;
    uint8_t ch = (uint8_t)channel;
    int32_t extra = 0;
    int32_t a, b;

    SLOT(0x124, read_fn)(f.codes);
    get_sar_sig_ref(f.codes[1], &f.sig, &f.ref);
    f.sig = (uint16_t)(int16_t)(f.sig - 40);
    if (ch >= 8)
        extra = 8;
    a = SLOT(0x104, db_fn)((int16_t)f.sig, 3);
    b = SLOT(0x104, db_fn)(f.ref, 3);
    return (uint32_t)(int32_t)(int16_t)(a + extra + 218 - b);
}
