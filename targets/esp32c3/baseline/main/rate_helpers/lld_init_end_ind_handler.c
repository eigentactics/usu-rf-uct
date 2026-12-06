/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;

/* The timeout is stored at byte 16 of this symbol, not of a pointee. */
extern uint8_t sdk_cfg_bytes[] __asm__("sdk_cfg_priv_opts");

/* Keep these as calls to the same external symbols. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern void *fill_bytes(void *, int, size_t) __asm__("memset");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t read16(const void *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t read32(const void *p)
{
    return *(const alias_u32 *)p;
}

static inline void write16(void *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline void write32(void *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static inline uint8_t *entry_array(const uint8_t *env)
{
    return (uint8_t *)(uintptr_t)read32(env + 8);
}

static inline uint32_t max_u32(uint32_t a, uint32_t b)
{
    return a < b ? b : a;
}

typedef const uint8_t *(*get_config_fn)(void);
typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*one_uint_fn)(uint32_t);
typedef void (*two_uint_fn)(uint32_t, uint32_t);
typedef void (*three_uint_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*one_ptr_fn)(void *);
typedef void (*start_fn)(uint32_t, void *, void *);
typedef uint32_t (*query_fn)(uint32_t);
typedef uint32_t (*limits_fn)(uint32_t, uint16_t *, uint16_t *);
typedef void (*address_flag_fn)(const void *, uint32_t, uint32_t);
typedef uint32_t (*address_lookup_fn)(const void *, uint32_t);
typedef void (*address_update_fn)(uint32_t, const void *, uint32_t);
typedef void (*coex_param_fn)(uint32_t, uint32_t, const void *);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

uint32_t lld_init_end_ind_handler(void *unused, void *indication)
{
    const uint8_t *msg = indication;
    const uint32_t phy_index = msg[38];
    const uint32_t handle = msg[0];
    uint32_t connected = msg[1];
    const uint8_t *config;
    uint8_t *env;
    uint8_t *entries;
    uint8_t *entry;
    uint8_t *pending;
    const uint32_t entry_offset = 68u * handle;

    (void)unused;

    config = SLOT(r_plf_funcs_p, 56, get_config_fn)();
    if (handle >= config[13])
        SLOT(r_plf_funcs_p, 12, assert_fn)(handle, 0, "llm_init.c", 685);

    env = p_llm_env;
    entries = entry_array(env);
    entry = entries + entry_offset;
    if (entry[64] != 5) {
        uint32_t state = entries[68u * msg[0] + 64u];
        SLOT(r_plf_funcs_p, 12, assert_fn)(handle, state, "llm_init.c", 930);
        return 0;
    }

    pending = (uint8_t *)(uintptr_t)read32(entry);
    if (pending == NULL) {
        connected = 0;
        SLOT(r_ip_funcs_p, 1208, two_uint_fn)(0x200e, 0);
        entry_array(p_llm_env)[entry_offset + 64u] = 0;
    } else {
        void **hooks = bt_rf_coex_hooks_p;
        if (hooks != NULL && hooks[0] != NULL)
            SLOT(hooks, 0, three_uint_fn)(handle, env[215] == 2 ? 3 : 1, 0);

        void **start_table = r_ip_funcs_p;
        uint8_t *start_env = p_llm_env;

        if (connected == 0) {
            entry_array(start_env)[entry_offset + 64u] = 0;
        } else {
            const uint8_t *phy = pending + 16u * phy_index;
            const uint8_t *peer = msg + 14;
            _Alignas(4) uint8_t start_params[40];
            uint32_t minimum;
            uint32_t maximum;
            uint32_t callback;
            uint8_t mode;

            copy_bytes(start_params, msg + 20, 4);
            copy_bytes(start_params + 4, msg + 44, 3);
            write16(start_params + 10, read16(msg + 24));
            write16(start_params + 12, read16(phy + 18));
            start_params[7] = 0;
            write16(start_params + 8, 0);
            write16(start_params + 14, read16(phy + 20));
            start_params[21] = msg[48];
            copy_bytes(start_params + 16, start_env + 29, 5);
            start_params[22] = msg[49];
            write16(start_params + 24, 0);
            write32(start_params + 28, 0);
            write32(start_params + 32, read32(msg + 28));
            start_params[36] = msg[39];
            start_params[37] = 0;
            start_params[38] = msg[52];
            SLOT(start_table, 1688, start_fn)(handle, start_params,
                                             start_env + 156);

            env = p_llm_env;
            if (env[34] == 0) {
                env[34] = 1;
                SLOT(r_modules_funcs_p, 196, three_uint_fn)(
                    4, 0, 100u * read16(sdk_cfg_bytes + 16));
            }

            env = p_llm_env;
            entry = entry_array(env) + entry_offset;
            write32(entry + 20, read16(msg + 26));
            write32(entry + 16, 2u * read16(msg + 24));
            minimum = max_u32(read16(phy + 22), 2);
            maximum = read16(phy + 24);
            write32(entry + 24, minimum);
            write32(entry + 28, max_u32(maximum, minimum));
            write16(entry + 32, (uint16_t)handle);

            mode = 0;
            callback = 0;
            if (env[216] != 0) {
                mode = 4;
                callback = (uint32_t)(uintptr_t)r_ip_funcs_p[1504 / 4];
            }
            entry[34] = mode;
            write32(entry + 36, callback);

            config = SLOT(r_plf_funcs_p, 56, get_config_fn)();
            if (config[21] == 1) {
                uint32_t link = entry[32];
                uint32_t old = read32(entry + 28);
                uint32_t period = SLOT(r_ip_funcs_p, 832, query_fn)(link);
                write32(entry + 28, max_u32((period >> 1) / 625u, old));

                old = read32(entry + 24);
                period = SLOT(r_ip_funcs_p, 832, query_fn)(link);
                write32(entry + 24, max_u32((period >> 1) / 625u, old));
            } else {
                config = SLOT(r_plf_funcs_p, 56, get_config_fn)();
                if (config[21] == 2) {
                    uint16_t upper;
                    uint16_t lower;
                    if (SLOT(r_ip_funcs_p, 836, limits_fn)(entry[32], &upper,
                                                          &lower) == 0) {
                        write32(entry + 28, upper);
                        write32(entry + 24, lower);
                    }
                }
            }

            SLOT(r_ip_funcs_p, 1788, one_ptr_fn)(entry + 12);

            entry = entry_array(p_llm_env) + entry_offset;
            copy_bytes(entry + 4, peer, 6);
            uint32_t address_type = msg[32];
            entry[40] = 0;
            entry[65] = (uint8_t)(address_type & 1u);
            entry[64] = 9;
            SLOT(r_ip_funcs_p, 648, address_flag_fn)(peer, address_type, 1);
            uint32_t index =
                SLOT(r_ip_funcs_p, 1224, address_lookup_fn)(peer, msg[32]);
            if (index <= 11 &&
                (((const uint8_t *)p_llm_env)[45u + 10u * index] & 2u) != 0)
                SLOT(r_ip_funcs_p, 704, address_update_fn)(index, peer, msg[32]);

            SLOT(r_ip_funcs_p, 116, one_uint_fn)(handle);

            hooks = bt_rf_coex_hooks_p;
            if (hooks != NULL) {
                if (hooks[0] != NULL)
                    SLOT(hooks, 0, three_uint_fn)(handle, 7, 1);

                hooks = bt_rf_coex_hooks_p;
                coex_param_fn report = SLOT(hooks, 4, coex_param_fn);
                if (report != NULL) {
                    uint8_t *current = entry_array(p_llm_env) + entry_offset;
                    _Alignas(4) uint8_t params[12];
                    write16(params, read16(msg + 24));
                    write16(params + 2, read16(phy + 18));
                    write16(params + 4, (uint16_t)read32(current + 28));
                    params[6] = 1;
                    params[7] = 0;
                    params[8] = 0;
                    params[9] = 0;
                    params[10] = 0;
                    params[11] = 0;
                    report(handle, 7, params);
                }
            }
        }
    }

    uint8_t status = (uint8_t)((connected ^ 1u) << 1);
    uint32_t enhanced = SLOT(r_ip_funcs_p, 1248, query_fn)(9);
    uint32_t size = enhanced != 0 ? 32u : 20u;
    uint8_t *event = SLOT(r_modules_funcs_p, 200, alloc_fn)(0x1104, 0, 62, size);

    fill_bytes(event, 0, size);
    event[0] = enhanced != 0 ? 10 : 1;
    event[1] = status;
    if (connected != 0) {
        unsigned timing_offset;
        write16(event + 2, (uint16_t)handle);
        if (enhanced != 0) {
            copy_bytes(event + 6, msg + 14, 6);
            if ((pending[1] & 2u) != 0)
                copy_bytes(event + 12, msg + 2, 6);
            else
                fill_bytes(event + 12, 0, 6);

            if ((msg[32] & 2u) != 0)
                copy_bytes(event + 18, msg + 8, 6);
            else
                fill_bytes(event + 18, 0, 6);

            event[5] = msg[32];
            timing_offset = 24;
        } else {
            uint8_t address_type = msg[32];
            if ((address_type & 2u) != 0) {
                event[5] = 1;
                copy_bytes(event + 6, msg + 8, 6);
            } else {
                event[5] = address_type & 1u;
                copy_bytes(event + 6, msg + 14, 6);
            }
            timing_offset = 12;
        }

        const uint8_t *phy = pending + 16u * phy_index;
        write16(event + timing_offset, read16(msg + 24));
        write16(event + timing_offset + 2, read16(phy + 18));
        write16(event + timing_offset + 4, read16(phy + 20));
        event[timing_offset + 6] = msg[49];
    }
    SLOT(r_ip_funcs_p, 140, one_ptr_fn)(event);

    entry = entry_array(p_llm_env) + entry_offset;
    uint32_t outstanding = read32(entry);
    if (outstanding != 0) {
        SLOT(r_modules_funcs_p, 216, one_ptr_fn)(
            (void *)(uintptr_t)(outstanding - 12u));
        write32(entry_array(p_llm_env) + entry_offset, 0);
    }

    if (connected != 0) {
        event = SLOT(r_modules_funcs_p, 200, alloc_fn)(0x1104, 0, 62, 6);
        event[0] = 20;
        uint8_t algorithm = msg[52];
        write16(event + 2, (uint16_t)handle);
        event[4] = algorithm;
        SLOT(r_ip_funcs_p, 140, one_ptr_fn)(event);
    }

    return 0;
}
