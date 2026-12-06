/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * Link these references to the original data symbols in cm_data.c.o.
 * If those symbols are local, expose them when linking this replacement.
 * The disassembly does not contain the bytes of the .LC5 format string.
 */
extern const void *comp_1;
extern void bt_mesh_lib_log_error(const char *format, ...);

static uint32_t load_word(const unsigned char *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

int bt_mesh_comp_1_register(const void *composition)
{
    const unsigned char *p = composition;

    if (p == NULL || load_word(p) == 0 || load_word(p + 4) == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    comp_1 = composition;
    return 0;
}
