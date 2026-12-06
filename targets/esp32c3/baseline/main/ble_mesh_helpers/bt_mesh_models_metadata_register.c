/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * Bind these declarations to the original storage and format strings.
 * Any object-local symbols must be made visible to this translation unit
 * when integrating the replacement; the disassembly does not give the
 * contents of .LC5 or .LC16.
 */
extern const void *metadata_0;
extern const void *metadata_128;

extern const void *bt_mesh_ext_config_get(void);
extern void bt_mesh_lib_log_error(const char *format, ...);

static uint32_t load_word(const void *address)
{
    uint32_t word;
    memcpy(&word, address, sizeof word);
    return word;
}

int bt_mesh_models_metadata_register(const void *metadata, unsigned int page)
{
    if (metadata == 0 ||
        load_word(metadata) == 0 ||
        load_word((const unsigned char *)metadata + 4) == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter",
                              __func__);
        return -22;
    }

    if (page == 0) {
        if ((load_word(bt_mesh_ext_config_get()) & (UINT32_C(1) << 27)) != 0) {
            metadata_0 = metadata;
            return 0;
        }
    } else if (page == 128) {
        if ((load_word(bt_mesh_ext_config_get()) & (UINT32_C(1) << 28)) != 0) {
            metadata_128 = metadata;
            return 0;
        }
    }

    bt_mesh_lib_log_error("Invalid Metadata Page %d", page);
    return -22;
}
