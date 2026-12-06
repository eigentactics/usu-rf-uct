/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Link against the original storage for comp_1 and comp_128. If those
 * symbols are local in the archive member, expose them when relinking.
 *
 * Bind bt_mesh_comp_page_check_warn_fmt to the original .LC7 string.
 * The disassembly identifies that string but does not include its bytes.
 */
typedef uint32_t mesh_word __attribute__((__may_alias__));

extern const volatile mesh_word comp_1;
extern const volatile mesh_word comp_128;
extern const char bt_mesh_comp_page_check_warn_fmt[];

extern const void *bt_mesh_ext_config_get(void);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

static int page_available(uint32_t mask, const volatile mesh_word *slot)
{
    const volatile mesh_word *config = bt_mesh_ext_config_get();

    return ((*config & mask) != 0u) && (*slot != 0u);
}

/* The two arguments and the result are represented as RV32 register words. */
uint32_t bt_mesh_comp_page_check(uint32_t page, uint32_t prefer_128)
{
    const uint32_t page_1_mask = UINT32_C(1) << 25;
    const uint32_t page_128_mask = UINT32_C(1) << 26;
    int try_128;

    switch (page) {
    case 0:
        return 0;

    case 1:
        if (page_available(page_1_mask, &comp_1))
            return 1;
        bt_mesh_lib_log_warn("Composition Data Page %d not exists", 1);
        if (prefer_128 == 0u)
            return 0;
        try_128 = 1;
        break;

    case 128:
        if (page_available(page_128_mask, &comp_128))
            return 128;
        bt_mesh_lib_log_warn("Composition Data Page %d not exists", 128);
        try_128 = (prefer_128 != 0u);
        break;

    default:
        bt_mesh_lib_log_warn("Composition Data Page %d not exists", page);
        try_128 = (prefer_128 != 0u || page > 128u);
        break;
    }

    if (try_128 && page_available(page_128_mask, &comp_128))
        return 128;

    return (uint32_t)page_available(page_1_mask, &comp_1);
}
