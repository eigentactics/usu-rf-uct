/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

int coex_version_get_value(uint8_t *version)
{
    if (version == 0)
        return 0x102;
    version[0] = 2;
    version[1] = 0;
    version[2] = 0;
    return 0;
}
