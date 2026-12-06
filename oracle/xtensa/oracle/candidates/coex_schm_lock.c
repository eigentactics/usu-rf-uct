/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t coex_schm_env[64] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern void **g_coa_funcs_p;

int coex_schm_lock(void)
{
    void *mutex = *(void **)(coex_schm_env + 16);

    if (mutex == 0)
        return 0x103;
    return ((int (*)(void *, uint32_t))g_coa_funcs_p[0x18 / 4])(mutex, 0xffffffffu) == 1 ? 0 : -1;
}
