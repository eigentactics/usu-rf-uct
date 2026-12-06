/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t ulp_ext_code_set(uint32_t a, uint32_t code)
{
    if ((uint8_t)a != 0) {
        uint32_t read = SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))(97, 0, 4);

        phy_param[159] = (uint8_t)read;
        phy_param[160] = (uint8_t)read;
        SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(97, 0, 6, read);
        SLOT(0x198, void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))(97, 0, 5, 6, 6, 1);
    } else {
        SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(97, 0, 6, (uint8_t)code);
    }
    return a;
}
