/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void *r_hli_funcs_p;

typedef uint32_t (*context_fn)(void *);
typedef uint32_t (*read_fn)(void *, uint32_t);
typedef uint32_t (*event_fn)(uint32_t);
typedef uint32_t (*lookup_fn)(uint32_t);
typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);
typedef void (*acl_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*warn_fn)(uint32_t, uint32_t, const char *, uint32_t);

static const uint8_t header_length[6] = {0, 3, 4, 0, 2, 8};
static const char source_file[] = "h4tl.c";

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_le16(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

uint32_t r_h4tl_rx_done(void *context, uint32_t status)
{
    uint8_t *rx = context;
    uint32_t type;
    void **modules;
    uint8_t *payload;

    if (status != 0) {
        modules = r_modules_funcs_p;
        if (status == 1 || rx[20] != 0)
            return ((context_fn)modules[25])(context);
        return ((context_fn)modules[30])(context);
    }

    switch (rx[20]) {
    case 0:
        type = rx[19];
        modules = r_modules_funcs_p;
        rx[21] = (uint8_t)type;
        switch (type) {
        case 1:
        case 2:
        case 4:
        case 5:
            return ((read_fn)modules[27])(context, header_length[type]);
        default:
            return ((context_fn)modules[25])(context);
        }

    case 1:
        type = rx[21];
        switch (type) {
        case 1:
            return ((event_fn)r_modules_funcs_p[66])(9);
        case 2:
            return ((event_fn)r_modules_funcs_p[66])(11);
        case 5: {
            lookup_fn lookup = (lookup_fn)((void **)r_hli_funcs_p)[4];
            uint32_t destination = lookup(load_le16(rx + 12));
            uint32_t length;

            if ((uint8_t)destination == 255) {
                alloc_fn allocate = (alloc_fn)r_modules_funcs_p[50];
                payload = allocate(0x0daf, 8, load_le16(rx + 12),
                                   load_le16(rx + 16));
                store_le16(payload - 2, load_le16(rx + 10));
            } else {
                uint32_t source;
                alloc_fn allocate;

                lookup = (lookup_fn)((void **)r_hli_funcs_p)[4];
                source = lookup(load_le16(rx + 14));
                modules = r_modules_funcs_p;
                store_le16(rx + 14, source);
                allocate = (alloc_fn)modules[50];
                payload = allocate(load_le16(rx + 10), destination, source,
                                   load_le16(rx + 16));
            }

            length = load_le16(rx + 16);
            modules = r_modules_funcs_p;
            if (length != 0) {
                store_le32(rx + 4, (uint32_t)(uintptr_t)payload);
                store_le16(rx + 8, 0);
                return ((read_fn)modules[29])(context, length);
            }

            ((send_fn)modules[56])(payload);
            return ((context_fn)r_modules_funcs_p[30])(context);
        }
        default:
            return ((warn_fn)r_plf_funcs_p[3])(type, rx[22], source_file, 851);
        }

    case 2:
        type = rx[21];
        switch (type) {
        case 1:
            return ((event_fn)r_modules_funcs_p[66])(10);
        case 2:
            ((acl_fn)r_ip_funcs_p[1])(load_le16(rx + 10),
                                     load_le16(rx + 12),
                                     load_le16(rx + 8));
            return ((context_fn)r_modules_funcs_p[30])(context);
        case 5:
            ((send_fn)r_modules_funcs_p[56])(
                (void *)(uintptr_t)load_le32(rx + 4));
            return ((context_fn)r_modules_funcs_p[30])(context);
        default:
            return ((warn_fn)r_plf_funcs_p[3])(type, rx[22], source_file, 970);
        }

    case 3: {
        uint32_t in_sync = ((context_fn)r_modules_funcs_p[26])(context);
        modules = r_modules_funcs_p;
        return ((context_fn)modules[in_sync != 0 ? 30 : 28])(context);
    }

    default:
        return ((assert_fn)r_plf_funcs_p[2])(0, source_file, 999);
    }
}
