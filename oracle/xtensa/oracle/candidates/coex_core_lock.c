/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t coex_env[4];
extern void **g_coa_funcs_p;   /* OS adapter table */

#define in_isr() (((int (*)(void))g_coa_funcs_p[0x20 / 4])())
#define take_from_isr(m, w) (((int (*)(void *, int *))g_coa_funcs_p[0x10 / 4])((m), (w)))
#define yield_from_isr() (((void (*)(void))g_coa_funcs_p[0x04 / 4])())
#define take(m, t) (((int (*)(void *, uint32_t))g_coa_funcs_p[0x18 / 4])((m), (t)))

int coex_core_lock(void)
{
    int woken = 0;
    int result;
    void *mutex = (void *)coex_env[0];

    if (mutex == 0)
        return 0x103;
    if (in_isr()) {
        result = take_from_isr((void *)coex_env[0], &woken);
        if (woken)
            yield_from_isr();
    } else {
        result = take((void *)coex_env[0], 0xffffffffu);
    }
    return result == 1 ? 0 : -1;
}
