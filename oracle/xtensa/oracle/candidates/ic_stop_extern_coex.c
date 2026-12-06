/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern int coex_schm_status_bit_clear(uint32_t type, uint32_t status);
extern void coex_core_disable(void);
extern void hal_clr_extern_pti(void);
extern void hal_disable_extern_coex(void);

void ic_stop_extern_coex(void)
{
    coex_schm_status_bit_clear(3, 2);
    coex_schm_status_bit_clear(3, 1);
    coex_core_disable();
    hal_clr_extern_pti();
    hal_disable_extern_coex();
}
