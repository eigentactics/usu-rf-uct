/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_rw_init_sem[];
extern uint8_t g_rw_schd_queue[];
extern uint8_t g_rw_controller_task_handle[];
extern uint8_t g_bt_plf_log_level[];
extern void *g_waking_sleeping_sem;
extern void *btdm_env_p;
extern void *sdk_cfg_priv_opts;

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t r_plf_funcs_ro[];
extern uint8_t r_modules_funcs_ro[];
extern uint8_t r_ip_funcs_ro[];

extern int ets_printf(const char *, ...);
extern void btdm_funcs_table_destroy(void);
extern void btdm_controller_deinit_internal(void);
extern void btdm_controller_task(void *);
extern void sdk_config_set_mask(uint32_t);
extern void sdk_config_set_opts_ext(void *);
extern void sdk_config_overwrite_priv_opts(void);
extern void sdk_config_set_derived_opts(void);
extern void *btdm_hli_get_funcs(void);
extern void *btdm_hli_get_null_funcs(void);
extern void btdm_hli_funcs_register(void *);

/* Use non-builtin C identifiers to retain the external memory calls. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern void *fill_bytes(void *, int, size_t) __asm__("memset");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint8_t load8(const void *base, size_t off)
{
    return ((const volatile unsigned char *)base)[off];
}

static uint16_t load16(const void *base, size_t off)
{
    return *(const volatile alias_u16 *)((uintptr_t)base + off);
}

static uint32_t load32(const void *base, size_t off)
{
    return *(const volatile alias_u32 *)((uintptr_t)base + off);
}

static void store32(void *base, size_t off, uint32_t value)
{
    *(volatile alias_u32 *)((uintptr_t)base + off) = value;
}

static void *load_ptr(const void *base, size_t off)
{
    return (void *)(uintptr_t)load32(base, off);
}

static void store_ptr(void *base, size_t off, void *value)
{
    store32(base, off, (uint32_t)(uintptr_t)value);
}

static int32_t log_level(void)
{
    return (int32_t)load32(g_bt_plf_log_level, 0);
}

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

typedef void (*action_fn)(void);
typedef uint32_t (*test_fn)(void);
typedef void *(*get_fn)(void);
typedef void *(*alloc_fn)(uint32_t);
typedef void (*free_fn)(void *);
typedef void (*set_fn)(void *);
typedef void *(*create_fn)(uint32_t, uint32_t);
typedef uint32_t (*check_fn)(uint32_t);
typedef void (*setup_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*wait_fn)(void *, uint32_t);
typedef uint32_t (*task_create_fn)(void (*)(void *), const char *, uint32_t,
                                   void *, uint32_t, void *, uint32_t);

static void allocate_pool(size_t off, uint32_t size)
{
    alloc_fn alloc = SLOT(r_osi_funcs_p, 120, alloc_fn);
    void *env = btdm_env_p;

    store32(env, off + 4, size);
    store_ptr(env, off, alloc(size));
}

static void free_env_slot(size_t off)
{
    void *p = load_ptr(btdm_env_p, off);

    if (p != NULL) {
        SLOT(r_osi_funcs_p, 124, free_fn)(p);
        store_ptr(btdm_env_p, off, NULL);
    }
}

uint32_t btdm_controller_init(uint32_t config_addr)
{
    void *config = (void *)(uintptr_t)config_addr;
    const void *priv = &sdk_cfg_priv_opts;
    uint32_t result = (uint32_t)-1;
    uint32_t value, ready, size, n, extra;
    uint32_t pool0, pool1, pool2, pool3_size;
    uint8_t limits[2];
    void *p, *env;

    if (load32(g_rw_init_sem, 0) != 0)
        goto deinit;

    r_plf_funcs_p = SLOT(r_osi_funcs_p, 120, alloc_fn)(280);
    if (r_plf_funcs_p == NULL)
        goto table_failure;

    r_modules_funcs_p = SLOT(r_osi_funcs_p, 120, alloc_fn)(976);
    if (r_modules_funcs_p == NULL)
        goto table_failure;

    r_ip_funcs_p = SLOT(r_osi_funcs_p, 120, alloc_fn)(2532);
    if (r_ip_funcs_p == NULL)
        goto table_failure;

    copy_bytes(r_plf_funcs_p, r_plf_funcs_ro, 280);
    copy_bytes(r_modules_funcs_p, r_modules_funcs_ro, 976);
    copy_bytes(r_ip_funcs_p, r_ip_funcs_ro, 2532);
    SLOT(r_osi_funcs_p, 232, action_fn)();

    result = (uint32_t)-3;
    if (load32(config, 0) != UINT32_C(0x5a5aa5a5) ||
        load32(config, 4) != UINT32_C(0x02509280)) {
        if (log_level() > 0)
            ets_printf("Config struct mismatch: magic=%08x, ver=%08x\n", UINT32_C(0x5a5aa5a5), UINT32_C(0x02509280));
        goto deinit;
    }

    value = load32(config, 44);
    if ((uint8_t)((value >> 16) - 1u) > 1u ||
        (uint8_t)((value >> 24) - 1u) > 1u) {
        if (log_level() > 0)
            ets_printf("Hardware Target Code Invalid: 0x%x\n", value);
        goto deinit;
    }

    if (load8(config, 48) <= 1)
        ((volatile unsigned char *)config)[48] = 2;

    value = load16(config, 52);
    if (value > 256) {
        if (log_level() > 0)
            ets_printf("Invalid scan backoff upperlimitmax: 0x%x\n", value);
        goto deinit;
    }

    value = load8(config, 30);
    if (value > 15) {
        if (log_level() > 0)
            ets_printf("Default Tx Power Invalid: 0x%x\n", value);
        goto deinit;
    }

    SLOT(r_plf_funcs_p, 68, set_fn)(config);
    sdk_config_set_mask(load32(config, 32));
    sdk_config_set_opts_ext((unsigned char *)config + 32);
    sdk_config_overwrite_priv_opts();
    sdk_config_set_derived_opts();

    p = SLOT(r_plf_funcs_p, 240, get_fn)();
    if (load8(p, 30) != 0) {
        result = (uint32_t)-11;
        if (log_level() > 0)
            ets_printf("Controller lib error, need flash lib\n");
        goto deinit;
    }

    if (load8(config, 23) == 0 &&
        SLOT(r_plf_funcs_p, 232, check_fn)(load32(config, 24)) != 0)
        goto deinit;

    p = SLOT(r_plf_funcs_p, 56, get_fn)();
    limits[0] = load8(p, 13);
    limits[1] = load8(priv, 11);
    SLOT(r_plf_funcs_p, 36, set_fn)(limits);

    p = load8(priv, 10) ? btdm_hli_get_funcs() : btdm_hli_get_null_funcs();
    btdm_hli_funcs_register(p);

    p = SLOT(r_osi_funcs_p, 116, alloc_fn)(40);
    btdm_env_p = p;
    if (p == NULL)
        goto env_failure;
    fill_bytes(p, 0, 40);

    ready = SLOT(r_ip_funcs_p, 580, test_fn)();
    if (SLOT(r_ip_funcs_p, 1232, test_fn)() == 0)
        ready = 0;
    if (SLOT(r_ip_funcs_p, 228, test_fn)() == 0)
        ready = 0;
    if (load8(priv, 9) != 0 && SLOT(r_plf_funcs_p, 76, test_fn)() == 0)
        ready = 0;
    if (SLOT(r_ip_funcs_p, 68, test_fn)() == 0 || (ready & 1u) == 0)
        goto env_failure;

    p = SLOT(r_plf_funcs_p, 56, get_fn)();
    size = 600u + 230u * load8(p, 13);
    p = SLOT(r_plf_funcs_p, 56, get_fn)();
    size += 12u * (load8(p, 13) + 2u);
    extra = load8(priv, 11);
    p = SLOT(r_plf_funcs_p, 56, get_fn)();
    value = load8(priv, 10);
    n = load8(p, 13);
    if (value != 0)
        size += 224u * extra + 136u * n;
    allocate_pool(0, ((size + 3u) & ~UINT32_C(3)) + 12u);

    p = SLOT(r_plf_funcs_p, 56, get_fn)();
    n = load8(p, 13);
    size = 4574u + 520u * n;
    p = SLOT(r_plf_funcs_p, 240, get_fn)();
    if (load8(p, 24) != 0)
        size += 1650u;

    value = load8(priv, 10);
    extra = load8(priv, 11);
    if (value != 0) {
        extra *= 400u;
        size += extra < 6144u ? 6144u : extra;
    }
    allocate_pool(8, ((size + 3u) & ~UINT32_C(3)) + 12u);

    p = SLOT(r_plf_funcs_p, 240, get_fn)();
    size = 656u;
    if (load8(p, 35) != 0) {
        p = SLOT(r_plf_funcs_p, 240, get_fn)();
        size += 16u * load16(p, 8);
        p = SLOT(r_plf_funcs_p, 240, get_fn)();
        size += 12u * load16(p, 6);
    }
    allocate_pool(16, size + 12u);

    if (load8(priv, 10) != 0)
        allocate_pool(24, 3084);

    env = btdm_env_p;
    pool0 = load32(env, 0);
    if (pool0 == 0)
        goto env_failure;
    pool1 = load32(env, 8);
    if (pool1 == 0)
        goto env_failure;
    pool2 = load32(env, 16);
    if (pool2 == 0)
        goto env_failure;
    pool3_size = load32(env, 28);
    if (pool3_size != 0 && load32(env, 24) == 0)
        goto env_failure;

    if (log_level() > 2)
        ets_printf("RWIP Heap alloc: ENV [%p %d], MSG [%p %d], NORET [%p %d], DB [%p %d]\n", pool0, load32(env, 4), pool1, load32(env, 12),
                   pool2, load32(env, 20), load32(env, 24), pool3_size);

    p = SLOT(r_plf_funcs_p, 56, get_fn)();
    if (load8(p, 23) != 0) {
        p = SLOT(r_plf_funcs_p, 56, get_fn)();
        if (load8(p, 23) == 1) {
            env = btdm_env_p;
            p = SLOT(r_osi_funcs_p, 120, alloc_fn)(12);
            store_ptr(env, 36, p);
            p = load_ptr(btdm_env_p, 36);
            if (p == NULL)
                goto env_failure;
            fill_bytes(p, 0, 12);
        }
    }

    if (log_level() > 2) {
        env = btdm_env_p;
        ets_printf("Uart ENV [%p], VHCI ENV [%p]\n", load32(env, 32), load32(env, 36));
    }

    p = SLOT(r_osi_funcs_p, 36, create_fn)(1, 0);
    store_ptr(g_rw_init_sem, 0, p);
    if (p == NULL) {
        result = (uint32_t)-5;
        goto deinit;
    }

    p = SLOT(r_osi_funcs_p, 76, create_fn)(5, 8);
    store_ptr(g_rw_schd_queue, 0, p);
    if (p == NULL) {
        result = (uint32_t)-6;
        goto deinit;
    }

    {
        create_fn create_sem = SLOT(r_osi_funcs_p, 36, create_fn);
        env = SLOT(r_plf_funcs_p, 248, get_fn)();
        store_ptr(env, 8, create_sem(1, 0));
    }
    p = SLOT(r_plf_funcs_p, 248, get_fn)();
    if (load32(p, 8) == 0) {
        result = (uint32_t)-7;
        goto deinit;
    }

    g_waking_sleeping_sem = SLOT(r_osi_funcs_p, 36, create_fn)(1, 1);
    if (g_waking_sleeping_sem == NULL)
        return (uint32_t)-8;

    {
        task_create_fn create_task = SLOT(r_osi_funcs_p, 100, task_create_fn);
        uint32_t stack_size, priority, core;

        p = SLOT(r_plf_funcs_p, 56, get_fn)();
        stack_size = load16(p, 8);
        p = SLOT(r_plf_funcs_p, 56, get_fn)();
        priority = load8(p, 10);
        p = SLOT(r_plf_funcs_p, 56, get_fn)();
        core = load8(p, 11);

        if (create_task(btdm_controller_task, "btController", stack_size,
                        NULL, priority, g_rw_controller_task_handle, core) != 1) {
            result = (uint32_t)-9;
            goto deinit;
        }
    }

    SLOT(r_plf_funcs_p, 40, setup_fn)(7, 0, 0, 1);
    (void)SLOT(r_osi_funcs_p, 52, wait_fn)(load_ptr(g_rw_init_sem, 0), 10000);
    return 0;

table_failure:
    if (log_level() > 0)
        ets_printf("Funcs table create fails\n");
    btdm_funcs_table_destroy();
    result = (uint32_t)-2;
    goto deinit;

env_failure:
    SLOT(r_ip_funcs_p, 576, action_fn)();
    SLOT(r_ip_funcs_p, 1228, action_fn)();
    SLOT(r_ip_funcs_p, 224, action_fn)();
    if (load8(priv, 9) != 0)
        SLOT(r_plf_funcs_p, 72, action_fn)();
    SLOT(r_ip_funcs_p, 64, action_fn)();

    free_env_slot(0);
    free_env_slot(8);
    free_env_slot(16);
    free_env_slot(24);
    free_env_slot(36);
    p = btdm_env_p;
    if (p != NULL) {
        SLOT(r_osi_funcs_p, 124, free_fn)(p);
        btdm_env_p = NULL;
    }
    result = (uint32_t)-4;

deinit:
    btdm_controller_deinit_internal();
    return result;
}
