/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern const uint8_t *bt_mesh_ext_net_get_dev_key_ca(void);
extern void bt_mesh_lib_log_debug(const char *format, ...);

/* Use a distinct C name so the compiler emits the external memcmp call. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");

/*
 * The disassembly identifies .LC9 but does not show its contents.
 * To link this replacement, make the original .LC9 available as a
 * link-visible symbol, or define it with the exact bytes from nppi.c.o.
 */

bool bt_mesh_dev_key_ca_valid(void)
{
    _Alignas(16) uint8_t zero_key[16] = {0};
    const uint8_t *key = bt_mesh_ext_net_get_dev_key_ca();

    if (mesh_memcmp(key, zero_key, sizeof zero_key) == 0) {
        return false;
    }

    bt_mesh_lib_log_debug("NpiDevKeyCaValid");
    return true;
}
