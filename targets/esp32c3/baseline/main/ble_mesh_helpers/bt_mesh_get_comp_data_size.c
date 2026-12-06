/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * This translation unit uses the RV32 register-width calling interface.
 * Any object-local dependencies below must be made link-visible. In
 * particular, .LC8 through .LC12 must resolve to the original format
 * strings; their bytes are not present in the supplied disassembly.
 */
typedef uint32_t mesh_word __attribute__((__may_alias__));

extern mesh_word comp_0;
extern mesh_word comp_1;
extern mesh_word comp_128;

extern const void *bt_mesh_ext_config_get(void);
extern uint32_t get_comp_data_size(const void *comp);
extern uint32_t get_comp_1_elem_size(const void *elem);
extern void bt_mesh_lib_log_warn(const char *format, ...);


uint32_t bt_mesh_get_comp_data_size(uint32_t page)
{
    switch (page) {
    case 0:
        return get_comp_data_size((const void *)(uintptr_t)comp_0);

    case 1: {
        const mesh_word *config = bt_mesh_ext_config_get();
        if ((*config & (UINT32_C(1) << 25)) == 0) {
            bt_mesh_lib_log_warn("Composition Data 1 not enabled");
            return 0;
        }

        const mesh_word *comp = (const mesh_word *)(uintptr_t)comp_1;
        if (comp == 0) {
            bt_mesh_lib_log_warn("Composition Data 1 not registered");
            return 0;
        }

        uint32_t count = comp[0];
        if (count == 0)
            return 0;

        uint32_t elem = comp[1];
        uint32_t end = elem + UINT32_C(12) * count;
        uint16_t total = 0;

        do {
            total = (uint16_t)((uint32_t)total +
                get_comp_1_elem_size((const void *)(uintptr_t)elem));
            elem += UINT32_C(12);
        } while (elem != end);

        return total;
    }

    case 128: {
        const mesh_word *config = bt_mesh_ext_config_get();
        if ((*config & (UINT32_C(1) << 26)) == 0) {
            bt_mesh_lib_log_warn("Composition Data 128 not enabled!");
            return 0;
        }

        uint32_t comp = comp_128;
        if (comp != 0)
            return get_comp_data_size((const void *)(uintptr_t)comp);

        bt_mesh_lib_log_warn("Composition Data 128 not registered");
        return 0;
    }

    default:
        bt_mesh_lib_log_warn("Unknown Composition Data Page %d", page);
        return 0;
    }
}
