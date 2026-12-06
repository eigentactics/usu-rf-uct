/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void (*bss_s_set_lpclk_source_cb)(void);   /* retail static s_set_lpclk_source_cb */

void coex_update_lpclk_interval(void)
{
    void (*callback)(void) = bss_s_set_lpclk_source_cb;

    if (callback != 0)
        callback();
}
