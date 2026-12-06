/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_coa_funcs_p;   /* OS adapter table */
extern char dram1_4[];         /* retail format string "[%u] coex event %u invalid (0x%x)\n" */
extern int coexist_printf(const char *format, ...);

#define REG(a) (*(volatile uint32_t *)(a))
#define SLOT(off, type) ((type)g_coa_funcs_p[(off) / 4])

int coex_hw_debug_matrix_config(uint32_t event)
{
    int result = 258;

    if (event <= 1) {
        result = SLOT(0x44, int (*)(uint32_t, uint32_t, uint32_t))(event, 33, event == 0);
        if (result == 0) {
            REG(0x600350a4) |= 7;
            return 0;
        }
    }
    coexist_printf(dram1_4, SLOT(0x2c, uint32_t (*)(void))(), event, result);
    return result;
}
