/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_sg {
    const uint8_t *data;
    size_t len;
};

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4,
               "ESP32-C3 ILP32 ABI required");
_Static_assert(offsetof(struct bt_mesh_sg, len) == 4 &&
               sizeof(struct bt_mesh_sg) == 8,
               "Unexpected scatter/gather descriptor layout");

extern const char *bt_hex(const void *data, size_t len);
extern void bt_mesh_lib_log_debug(const char *format, ...);
extern int bt_mesh_ext_hmac_sha_256(const uint8_t *key,
                                   const struct bt_mesh_sg *sg,
                                   size_t sg_count, uint8_t *out);

/*
 * The disassembly identifies the format strings by relocation but does
 * not include their bytes. Bind these symbols to the original
 * NUL-terminated .LC1 and .LC2 strings, respectively, from crypto.c.o.
 * The original local labels are not themselves linkable from this TU.
 */

int bt_mesh_prov_conf_epa(const uint8_t *key, const uint8_t *data,
                          uint8_t *out)
{
    const struct bt_mesh_sg sg = { data, 32 };

    bt_mesh_lib_log_debug("ConfirmationKey %s", bt_hex(key, 32));
    bt_mesh_lib_log_debug("RandomDevice %s", bt_hex(data, 32));

    return bt_mesh_ext_hmac_sha_256(key, &sg, 1, out);
}
