/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_track.o .text.phy_param_track. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint32_t phy_enter_critical(void);
extern void phy_exit_critical(uint32_t state);

typedef void (*self_fn)(void *);
typedef void (*track_fn)(uint32_t, uint32_t);

/* Inside a critical section, call slot 0x258 (the retail body loads the slot into a10 and calls through
 * it, so the callee receives its own address as its first argument), then slots 0x28c and 0x288 with the
 * two argument bytes.  Returns the first argument's low byte. */
uint32_t phy_param_track(uint32_t arg0, uint32_t arg1)
{
    uint32_t state = phy_enter_critical();
    uint8_t a = (uint8_t)arg0;
    uint8_t b = (uint8_t)arg1;
    self_fn first = SLOT(0x258, self_fn);

    first((void *)first);
    SLOT(0x28c, track_fn)(a, b);
    SLOT(0x288, track_fn)(a, b);
    phy_exit_critical(state);
    return a;
}
