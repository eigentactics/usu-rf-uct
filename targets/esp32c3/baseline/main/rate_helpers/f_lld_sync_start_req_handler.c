/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

/* Keep the three copy sites as calls to the external memcpy symbol. */
extern void *sync_req_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint16_t load_u16(const void *p)
{
    return *(const alias_u16 *)p;
}

static uint32_t load_u32(const void *p)
{
    return *(const alias_u32 *)p;
}

static uint8_t *load_addr(const void *p)
{
    return (uint8_t *)(uintptr_t)load_u32(p);
}

struct sync_start_args {
    const uint8_t *data;
    uint32_t value24;
    uint16_t value28;
    uint8_t value30;
    uint8_t value31;
    uint16_t config10;
    uint16_t config12;
};

typedef uint8_t *(*map_offset_fn)(uint16_t);
typedef void (*report_fn)(uint32_t, const char *, uint32_t);
typedef void (*sync_start_fn)(uint8_t, struct sync_start_args *);

uint32_t f_lld_sync_start_req_handler(uint32_t unused, uint32_t request)
{
    (void)unused;
    const uint8_t *req = (const uint8_t *)(uintptr_t)request;
    const uint32_t activity_offset = (uint32_t)req[0] * 68u;
    uint8_t *env = p_llm_env;
    uint8_t *activity = load_addr(env + 8) + activity_offset;
    const uint8_t state = activity[64];

    if (state != 14u) {
        if (state != 0u)
            ((report_fn)r_plf_funcs_p[2])(0u, "llm_scan.c", 0x0a76u);
        return 0u;
    }

    uint8_t address[6];
    uint8_t flags;
    const uint16_t offset = load_u16(req + 32);

    if (offset != 0u) {
        const uint8_t *source =
            ((map_offset_fn)r_plf_funcs_p[47])((uint16_t)(offset + 24u));
        sync_req_memcpy(address, source, sizeof address);

        const uint8_t *table = ((map_offset_fn)r_plf_funcs_p[47])(0x0c60u);
        const uint8_t index =
            (uint8_t)(((uint32_t)offset - 0x0c60u) / 52u);
        flags = (uint8_t)(load_u16(table + (uint32_t)index * 52u) & 1u);
        if (req[34] == 1u && (req[40] & 0xc0u) == 0x40u)
            flags |= 2u;
    } else {
        sync_req_memcpy(address, req + 35, sizeof address);
        flags = req[34];
    }

    env = p_llm_env;
    activity = load_addr(env + 8) + activity_offset;
    activity[65] = flags;
    sync_req_memcpy(activity + 4, address, sizeof address);

    struct sync_start_args args;
    args.data = req + 2;
    args.value24 = load_u32(req + 24);
    activity = load_addr(env + 8) + activity_offset;
    const uint8_t value31 = req[31];
    const uint16_t value28 = load_u16(req + 28);
    activity[40] = value31;
    args.value28 = value28;
    args.value30 = req[30];
    args.value31 = value31;

    const uint8_t activity_id = req[0];
    const uint8_t *config = load_addr(activity);
    args.config10 = load_u16(config + 10);
    args.config12 = load_u16(config + 12);
    ((sync_start_fn)r_ip_funcs_p[92])(activity_id, &args);

    return 0u;
}
