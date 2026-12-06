/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * RV32 ILP32 ABI declarations. The listing does not contain the bytes of
 * the .LC objects. Bind the names below to the corresponding original
 * NUL-terminated strings when linking this replacement. If any referenced
 * helper or composition object is local in cm_data.c.o, it also needs a
 * link-visible binding.
 */

extern const void *comp_0;
extern const void *comp_1;
extern const void *comp_128;

extern const void *bt_mesh_ext_config_get(void);
extern int fetch_comp_data(void *, const void *, uint32_t, uint32_t, void *);
extern uint32_t get_comp_1_elem_size(const void *);
extern void get_comp_data_1(void *, void *);
extern size_t bt_mesh_ext_buf_simple_tailroom(const void *);
extern void *bt_mesh_ext_alloc_buf(size_t);
extern void *bt_mesh_ext_buf_simple_add_mem(void *, const void *, size_t);
extern void bt_mesh_ext_free_buf(void *);
extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4,
               "This translation unit requires RV32 ILP32");

static inline uint32_t load_u32(const void *base, size_t offset)
{
    uint32_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

static inline uint16_t load_u16(const void *base, size_t offset)
{
    uint16_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

static inline const unsigned char *load_ptr(const void *base, size_t offset)
{
    const unsigned char *value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

int bt_mesh_get_comp_data(void *buf, uint32_t page, uint32_t offset, void *arg3)
{
    switch (page) {
    case 0:
        return fetch_comp_data(buf, comp_0, 0, offset, arg3);

    case 128: {
        uint32_t config = load_u32(bt_mesh_ext_config_get(), 0);
        if ((config & (UINT32_C(1) << 26)) == 0) {
            bt_mesh_lib_log_error("Composition Data 128 not enabled!");
            return -134;
        }

        const void *comp = comp_128;
        if (comp == NULL) {
            bt_mesh_lib_log_error("Composition Data 128 not registered");
            return -19;
        }

        return fetch_comp_data(buf, comp, 128, offset, arg3);
    }

    case 1: {
        uint32_t config = load_u32(bt_mesh_ext_config_get(), 0);
        if ((config & (UINT32_C(1) << 25)) == 0) {
            bt_mesh_lib_log_error("Composition Data 1 not enabled");
            return -134;
        }

        const void *comp = comp_1;
        if (comp == NULL) {
            bt_mesh_lib_log_error("Composition Data 1 not registered");
            return -19;
        }

        uint32_t count = load_u32(comp, 0);
        uint32_t total = 0;

        if (count != 0) {
            uintptr_t elem = (uintptr_t)load_ptr(comp, 4);
            uintptr_t end = elem + (uintptr_t)count * 12u;
            do {
                total = (uint16_t)(total +
                                  get_comp_1_elem_size((const void *)elem));
                elem += 12u;
            } while (elem != end);
        }

        if (offset >= total) {
            bt_mesh_lib_log_warn("Too large offset %d for comp data 1, size %d", offset, total);
            return 0;
        }

        uint32_t remaining = total - offset;
        if (bt_mesh_ext_buf_simple_tailroom(buf) < remaining) {
            bt_mesh_lib_log_error("Too small buffer for comp data 1, %d, expected %d",
                                  (uint32_t)load_u16(buf, 6), remaining);
            return -22;
        }

        if (offset == 0) {
            get_comp_data_1(buf, arg3);
            return 0;
        }

        void *tmp = bt_mesh_ext_alloc_buf(total);
        if (tmp == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", "fetch_comp_data_1");
            return -12;
        }

        get_comp_data_1(tmp, NULL);
        uint32_t len = load_u16(tmp, 4);
        const unsigned char *data = load_ptr(tmp, 0);
        bt_mesh_ext_buf_simple_add_mem(buf, data + offset, len - offset);
        bt_mesh_ext_free_buf(tmp);
        return 0;
    }

    default:
        bt_mesh_lib_log_error("Invalid Composition Data Page %d", page);
        return -22;
    }
}
