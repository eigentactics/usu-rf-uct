/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const void *bt_mesh_ext_config_get(void);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern int fetch_models_metadata(void *dst, const void *metadata,
                                 uint32_t page, uintptr_t arg);
extern const void *metadata_0;
extern const void *metadata_128;

/*
 * The disassembly identifies these strings by relocation, not by content.
 * A separate-object build must make the original objects link-visible
 * under these names (including the metadata symbols if they are local).
 */

typedef uint32_t config_word_t __attribute__((__may_alias__));

int bt_mesh_get_models_metadata(void *dst, uint32_t page, uintptr_t arg)
{
    const void *metadata;
    uint32_t config;

    switch (page) {
    case 0:
        config = *(const config_word_t *)bt_mesh_ext_config_get();
        if ((config & (UINT32_C(1) << 27)) == 0) {
            bt_mesh_lib_log_error("Models Metadata 0 not enabled");
            return -134;
        }
        metadata = metadata_0;
        if (metadata == 0) {
            bt_mesh_lib_log_error("Models Metadata 0 not registered");
            return -19;
        }
        break;

    case 128:
        config = *(const config_word_t *)bt_mesh_ext_config_get();
        if ((config & (UINT32_C(1) << 28)) == 0) {
            bt_mesh_lib_log_error("Models Metadata 128 not enabled");
            return -134;
        }
        metadata = metadata_128;
        if (metadata == 0) {
            bt_mesh_lib_log_error("Models Metadata 128 not registered");
            return -19;
        }
        break;

    default:
        bt_mesh_lib_log_error("Invalid Models Metadata Page %d", page);
        return -22;
    }

    return fetch_models_metadata(dst, metadata, page, arg);
}
