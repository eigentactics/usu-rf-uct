/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

/*
 * RV32 ABI views of the archive symbols. The disassembly gives the
 * reference to .LC18, but not its contents. The link must make that
 * exact string available as .LC18, and expose the metadata symbols
 * if they are local in the original object.
 */
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern const void *bt_mesh_ext_config_get(void);

typedef uint32_t abi_word_t __attribute__((__may_alias__));

extern const volatile abi_word_t metadata_0;
extern const volatile abi_word_t metadata_128;

static uint32_t metadata_config_word(void)
{
    const volatile abi_word_t *config = bt_mesh_ext_config_get();
    return *config;
}

uint8_t bt_mesh_metadata_page_check(uint8_t page, bool fallback)
{
    const uint32_t page_0_mask = UINT32_C(1) << 27;
    const uint32_t page_128_mask = UINT32_C(1) << 28;

    if (page == 0) {
        if ((metadata_config_word() & page_0_mask) && metadata_0 != 0)
            return 0;
    } else if (page == 128) {
        if ((metadata_config_word() & page_128_mask) && metadata_128 != 0)
            return 128;
    }

    bt_mesh_lib_log_warn("Metadata Page %d not exists", (int)page);

    if (fallback || page > 128) {
        if ((metadata_config_word() & page_128_mask) && metadata_128 != 0)
            return 128;
    }

    if ((metadata_config_word() & page_0_mask) && metadata_0 != 0)
        return 0;

    return UINT8_MAX;
}
