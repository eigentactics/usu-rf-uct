/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t coex_env[4];
extern void **g_coa_funcs_p;   /* OS adapter table */

#define in_isr() (((int (*)(void))g_coa_funcs_p[0x20 / 4])())
#define give_from_isr(m, w) (((int (*)(void *, int *))g_coa_funcs_p[0x14 / 4])((m), (w)))
#define yield_from_isr() (((void (*)(void))g_coa_funcs_p[0x04 / 4])())
#define give(m) (((int (*)(void *))g_coa_funcs_p[0x1c / 4])((m)))

void coex_core_unlock_isra_0(void)
{
    int woken = 0;

    if (coex_env[0] == 0)
        return;
    if (in_isr()) {
        give_from_isr((void *)coex_env[0], &woken);
        if (woken)
            yield_from_isr();
    } else {
        give((void *)coex_env[0]);
    }
}
