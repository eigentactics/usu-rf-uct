/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * Build for little-endian RV32 ILP32 with a GNU-compatible C compiler.
 * The listing gives relocations but not the bytes of .LC19 through .LC27.
 * Supply those exact constants from arch_main.o under the indicated ELF
 * names, making them visible to this translation unit if they are local.
 */
extern const char lc19[] __asm__("w59_arch_main_LC19");
extern const char lc20[] __asm__("w59_arch_main_LC20");
extern const char lc21[] __asm__("w59_arch_main_LC21");
extern const char lc22[] __asm__("w59_arch_main_LC22");
extern const char lc23[] __asm__("w59_arch_main_LC23");
extern const char lc24[] __asm__("w59_arch_main_LC24");
extern const char lc25[] __asm__("w59_arch_main_LC25");
extern const char lc26[] __asm__("w59_arch_main_LC26");
extern const char lc27[] __asm__("w59_arch_main_LC27");

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4 &&
               sizeof(size_t) == 4, "requires ILP32");

extern void *volatile g_rw_init_sem;
extern void *volatile g_rw_schd_queue;
extern void *volatile g_waking_sleeping_sem;
extern void *volatile g_rw_controller_task_handle;
extern void *volatile btdm_env_p;
extern const void *volatile r_osi_funcs_p;
extern volatile int32_t g_bt_plf_log_level;
extern unsigned char sdk_cfg_priv_opts[];

extern int ets_printf(const char *, ...);
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern void btdm_controller_deinit_internal(void);
extern void btdm_controller_task(void *);

extern void r_sdk_config_set_opts(void *);
extern void sdk_config_set_mask(uint32_t);
extern void sdk_config_set_opts_ext(void *);
extern void sdk_config_overwrite_priv_opts(void);
extern void sdk_config_set_derived_opts(void);
extern const void *r_sdk_config_get_opts(void);
extern const void *r_sdk_config_get_opts_ext(void);
extern void r_sdk_config_set_hl_derived_opts(void *);
extern int r_h4tl_eif_register(void *);
extern const void *btdm_hli_get_funcs(void);
extern const void *btdm_hli_get_null_funcs(void);
extern void btdm_hli_funcs_register(const void *);

extern int r_lld_env_init(void);
extern int r_llm_env_init(void);
extern int r_ble_util_buf_env_init(void);
extern int r_flash_env_init(void);
extern int r_hci_tl_env_init(void);
extern void r_lld_env_deinit(void);
extern void r_llm_env_deinit(void);
extern void r_ble_util_buf_env_deinit(void);
extern void r_flash_env_deinit(void);
extern void r_hci_tl_env_deinit(void);

extern void *r_btdm_vnd_ol_task_env_get(void);
extern void r_btdm_task_post_hack(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x0(uint32_t);
extern void r_ble_log_internal_x1(uint32_t, int32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_hex(uint32_t, uint32_t, const void *);

/*
 * Use target word accesses rather than C pointer dereferences here. In
 * particular, the cleanup path issues a load from the reloaded environment
 * even if that pointer is still zero after the deinit callbacks.
 */
static inline uint32_t load_word(const void *base, unsigned offset)
{
    uint32_t value;
    uintptr_t address = (uintptr_t)base + offset;
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r"(value) : "r"(address) : "memory");
    return value;
}

static inline void store_word(void *base, unsigned offset, uint32_t value)
{
    uintptr_t address = (uintptr_t)base + offset;
    __asm__ volatile ("sw %0, 0(%1)"
                      : : "r"(value), "r"(address) : "memory");
}

typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline unsigned load_byte(const void *base, unsigned offset)
{
    return ((const volatile unsigned char *)base)[offset];
}

static inline unsigned load_half(const void *base, unsigned offset)
{
    return *(const volatile alias_u16 *)
        ((const unsigned char *)base + offset);
}

typedef void (*osi_void_fn)(void);
typedef void *(*osi_alloc_fn)(size_t);
typedef void (*osi_free_fn)(void *);
typedef void *(*osi_create_fn)(uint32_t, uint32_t);
typedef int (*osi_take_fn)(void *, uint32_t);
typedef int (*osi_task_create_fn)(void (*)(void *), const char *, uint32_t,
                                  void *, uint32_t, void *volatile *,
                                  uint32_t);

#define OSI(offset, type) ((type)(uintptr_t)load_word(r_osi_funcs_p, (offset)))

static inline void *word_pointer(uint32_t value)
{
    return (void *)(uintptr_t)value;
}

static inline uint32_t pointer_word(const void *pointer)
{
    return (uint32_t)(uintptr_t)pointer;
}

static inline unsigned heap_size(unsigned payload)
{
    return ((payload + 3u) & ~3u) + 12u;
}

static void allocate_heap(unsigned offset, unsigned size)
{
    osi_alloc_fn allocate = OSI(120, osi_alloc_fn);
    void *env = btdm_env_p;
    store_word(env, offset + 4, size);
    void *memory = allocate(size);
    store_word(env, offset, pointer_word(memory));
}

int btdm_controller_init(void *config)
{
    unsigned char *cfg = config;
    uint32_t scratch[8];
    void *env;
    void *memory;
    void *handle;
    unsigned n;
    unsigned size;
    unsigned extra;
    unsigned priv_count;
    unsigned hli_enabled;
    uint32_t env_log;
    const char *invalid_message;
    int result;

    if (g_rw_init_sem != NULL) {
        result = -1;
        goto fail;
    }

    if (g_bt_plf_log_level > 2)
        ets_printf(lc19);
    OSI(232, osi_void_fn)();

    if (load_word(cfg, 0) != UINT32_C(0x5a5aa5a5) ||
        load_word(cfg, 4) != UINT32_C(0x02509280)) {
        if (g_bt_plf_log_level > 0)
            ets_printf(lc20, UINT32_C(0x5a5aa5a5), UINT32_C(0x02509280));
        result = -3;
        goto fail;
    }

    n = load_word(cfg, 44);
    if ((uint8_t)((n >> 16) - 1u) > 1u ||
        (uint8_t)((n >> 24) - 1u) > 1u) {
        invalid_message = lc21;
        goto invalid_config;
    }

    if (load_byte(cfg, 48) <= 1u)
        ((volatile unsigned char *)cfg)[48] = 2;

    if (load_half(cfg, 52) > 256u) {
        invalid_message = lc22;
        goto invalid_config;
    }
    if (load_byte(cfg, 30) > 15u) {
        invalid_message = lc23;
        goto invalid_config;
    }

    r_sdk_config_set_opts(cfg);
    sdk_config_set_mask(load_word(cfg, 32));
    sdk_config_set_opts_ext(cfg + 32);
    sdk_config_overwrite_priv_opts();
    sdk_config_set_derived_opts();

    if (load_byte(r_sdk_config_get_opts_ext(), 30) == 0) {
        if (g_bt_plf_log_level > 0)
            ets_printf(lc24);
        result = -10;
        goto fail;
    }

    if (load_byte(cfg, 23) == 0 &&
        r_h4tl_eif_register(word_pointer(load_word(cfg, 24))) != 0) {
        result = -3;
        goto fail;
    }

    ((unsigned char *)scratch)[0] = load_byte(r_sdk_config_get_opts(), 13);
    ((unsigned char *)scratch)[1] = load_byte(sdk_cfg_priv_opts, 11);
    r_sdk_config_set_hl_derived_opts(scratch);

    if (load_byte(sdk_cfg_priv_opts, 10) != 0)
        btdm_hli_funcs_register(btdm_hli_get_funcs());
    else
        btdm_hli_funcs_register(btdm_hli_get_null_funcs());

    env = OSI(116, osi_alloc_fn)(40);
    btdm_env_p = env;
    if (env == NULL) {
        env_log = UINT32_C(0x80a80248);
        goto fail_env;
    }

    call_memset(env, 0, 40);
    n = (unsigned)r_lld_env_init();
    if (r_llm_env_init() == 0)
        n = 0;
    if (r_ble_util_buf_env_init() == 0)
        n = 0;
    if (load_byte(sdk_cfg_priv_opts, 9) != 0 && r_flash_env_init() == 0)
        n = 0;
    if (r_hci_tl_env_init() == 0 || (n & 1u) == 0) {
        env_log = UINT32_C(0x80a80249);
        goto fail_env;
    }

    size = 230u * load_byte(r_sdk_config_get_opts(), 13) + 600u;
    size += 12u * (load_byte(r_sdk_config_get_opts(), 13) + 2u);
    priv_count = load_byte(sdk_cfg_priv_opts, 11);
    {
        const void *opts = r_sdk_config_get_opts();
        hli_enabled = load_byte(sdk_cfg_priv_opts, 10);
        n = load_byte(opts, 13);
    }
    if (hli_enabled != 0)
        size += 224u * priv_count + 136u * n;
    allocate_heap(0, heap_size(size));

    n = load_byte(r_sdk_config_get_opts(), 13);
    size = 2u * (2287u + 260u * n);
    if (load_byte(r_sdk_config_get_opts_ext(), 24) != 0)
        size += 1650u;

    hli_enabled = load_byte(sdk_cfg_priv_opts, 10);
    priv_count = load_byte(sdk_cfg_priv_opts, 11);
    if (hli_enabled != 0) {
        extra = 400u * priv_count;
        size += extra < 6144u ? 6144u : extra;
    }
    allocate_heap(8, heap_size(size));

    size = 656;
    if (load_byte(r_sdk_config_get_opts_ext(), 35) != 0) {
        n = load_half(r_sdk_config_get_opts_ext(), 8);
        size += 16u * n;
        size += 12u * load_half(r_sdk_config_get_opts_ext(), 6);
    }
    {
        osi_alloc_fn allocate = OSI(120, osi_alloc_fn);
        env = btdm_env_p;
        size += 12u;
        store_word(env, 20, size);
        memory = allocate(size);
        hli_enabled = load_byte(sdk_cfg_priv_opts, 10);
        store_word(env, 16, pointer_word(memory));
    }
    if (hli_enabled != 0)
        allocate_heap(24, 3084);

    {
        uint32_t p0, p8, p16, size28;

        env = btdm_env_p;
        p0 = load_word(env, 0);
        if (p0 == 0)
            goto fail_heap;
        p8 = load_word(env, 8);
        if (p8 == 0)
            goto fail_heap;
        p16 = load_word(env, 16);
        if (p16 == 0)
            goto fail_heap;
        size28 = load_word(env, 28);
        if (size28 != 0 && load_word(env, 24) == 0)
            goto fail_heap;

        if (g_bt_plf_log_level > 2) {
            uint32_t p24 = load_word(env, 24);
            uint32_t size20 = load_word(env, 20);
            uint32_t size12 = load_word(env, 12);
            uint32_t size4 = load_word(env, 4);
            ets_printf(lc25, p0, size4, p8, size12,
                       p16, size20, p24, size28);
        }
    }

    if (load_byte(r_sdk_config_get_opts(), 23) != 0 &&
        load_byte(r_sdk_config_get_opts(), 23) == 1) {
        osi_alloc_fn allocate = OSI(120, osi_alloc_fn);
        void *current_env;
        env = btdm_env_p;
        memory = allocate(12);
        current_env = btdm_env_p;
        store_word(env, 36, pointer_word(memory));
        memory = word_pointer(load_word(current_env, 36));
        if (memory == NULL) {
            env_log = UINT32_C(0x80a8024b);
            goto fail_env;
        }
        call_memset(memory, 0, 12);
    }

    if (g_bt_plf_log_level > 2) {
        uint32_t p36, p32;
        env = btdm_env_p;
        p36 = load_word(env, 36);
        p32 = load_word(env, 32);
        ets_printf(lc26, p32, p36);
    }

    env = btdm_env_p;
    for (unsigned i = 0; i < 8; ++i)
        scratch[i] = load_word(env, 4u * i);
    r_ble_log_internal_hex(UINT32_C(0x40a8024c), 32, scratch);

    handle = OSI(36, osi_create_fn)(1, 0);
    g_rw_init_sem = handle;
    if (handle == NULL) {
        result = -5;
        goto fail;
    }

    handle = OSI(76, osi_create_fn)(5, 8);
    g_rw_schd_queue = handle;
    if (handle == NULL) {
        result = -6;
        goto fail;
    }

    {
        osi_create_fn create_sem = OSI(36, osi_create_fn);
        void *task_env = r_btdm_vnd_ol_task_env_get();
        handle = create_sem(1, 0);
        store_word(task_env, 8, pointer_word(handle));
    }
    if (load_word(r_btdm_vnd_ol_task_env_get(), 8) == 0) {
        result = -7;
        goto fail;
    }

    handle = OSI(36, osi_create_fn)(1, 1);
    g_waking_sleeping_sem = handle;
    if (handle == NULL)
        return -8;

    {
        osi_task_create_fn create_task = OSI(100, osi_task_create_fn);
        unsigned stack_size = load_half(r_sdk_config_get_opts(), 8);
        unsigned priority = load_byte(r_sdk_config_get_opts(), 10);
        unsigned core = load_byte(r_sdk_config_get_opts(), 11);

        if (create_task(btdm_controller_task, lc27, stack_size, NULL, priority,
                        &g_rw_controller_task_handle, core) != 1) {
            result = -9;
            goto fail;
        }
    }

    r_btdm_task_post_hack(7, 0, 0, 1);
    OSI(52, osi_take_fn)(g_rw_init_sem, 10000);
    n = load_byte(r_sdk_config_get_opts(), 11);
    r_ble_log_internal_x2(UINT32_C(0x40a8024e), 0, n);
    return 0;

invalid_config:
    if (g_bt_plf_log_level > 0)
        ets_printf(invalid_message);
    result = -3;
    goto fail;

fail_heap:
    env_log = UINT32_C(0x80a8024a);

fail_env:
    r_ble_log_internal_x0(env_log);
    r_lld_env_deinit();
    r_llm_env_deinit();
    r_ble_util_buf_env_deinit();
    if (load_byte(sdk_cfg_priv_opts, 9) != 0)
        r_flash_env_deinit();
    r_hci_tl_env_deinit();

    for (unsigned offset = 0; offset <= 36;
         offset += offset == 24 ? 12u : 8u) {
        memory = word_pointer(load_word(btdm_env_p, offset));
        if (memory != NULL) {
            OSI(124, osi_free_fn)(memory);
            store_word(btdm_env_p, offset, 0);
        }
    }
    env = btdm_env_p;
    if (env != NULL) {
        OSI(124, osi_free_fn)(env);
        btdm_env_p = NULL;
    }
    result = -4;

fail:
    btdm_controller_deinit_internal();
    r_ble_log_internal_x1(UINT32_C(0x80a8024f), result);
    return result;
}
