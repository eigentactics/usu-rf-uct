/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * Link these references to the original helper, metadata slots, and warning
 * strings. The disassembly identifies the strings by relocation, not by
 * content. If any of these symbols are local in cm_data.c.o, expose them
 * for linking and rename or remove the original public entry point.
 */
extern const void *bt_mesh_ext_config_get(void);
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern size_t get_models_metadata_size(const void *metadata);

extern const void *metadata_0;
extern const void *metadata_128;

static const char warn_missing_0[] = "Models Metadata 0 not registered";
static const char warn_missing_128[] = "Models Metadata 128 not registered";

size_t bt_mesh_get_models_metadata_size(uint32_t page)
{
    if (page != 0 && page != 128) {
        bt_mesh_lib_log_warn("Unknown Models Metadata Page %d", page);
        return 0;
    }

    uint32_t flags;
    const void *config = bt_mesh_ext_config_get();
    memcpy(&flags, config, sizeof flags);

    const uint32_t mask = UINT32_C(1) << (page == 0 ? 27 : 28);
    if ((flags & mask) == 0) {
        bt_mesh_lib_log_warn(page == 0 ? "Models Metadata 0 not enabled" : "Models Metadata 128 not enabled");
        return 0;
    }

    const void *metadata = page == 0 ? metadata_0 : metadata_128;
    if (metadata == NULL) {
        bt_mesh_lib_log_warn(page == 0 ? warn_missing_0 : warn_missing_128);
        return 0;
    }

    return get_models_metadata_size(metadata);
}
