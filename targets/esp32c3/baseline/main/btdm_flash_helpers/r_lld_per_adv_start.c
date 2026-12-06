/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * ESP32-C3 RV32IMC, little-endian ILP32, using GCC-compatible extensions.
 *
 * The listing does not include the bytes at the original .LC0 and .LC2.
 * Define PER_ADV_LC0 and PER_ADV_LC2 as the exact original string literals,
 * or bind the fallback symbols below to those NUL-terminated strings.
 * .LC0 is the assertion source string; .LC2 is the coexistence log format.
 */
#ifndef PER_ADV_LC0
extern const char r_lld_per_adv_start_lc0[] __asm__("w59_lld_per_adv_LC0");
#define PER_ADV_LC0 r_lld_per_adv_start_lc0
#endif
#ifndef PER_ADV_LC2
extern const char r_lld_per_adv_start_lc2[] __asm__("w59_lld_per_adv_LC2");
#define PER_ADV_LC2 r_lld_per_adv_start_lc2
#endif

extern uint8_t *volatile lld_per_adv_env[];
extern uint8_t *volatile p_lld_env;
extern const volatile uint8_t rwip_priority[];
extern const volatile uint8_t rwip_coex_cfg[];
extern const volatile uint8_t rwip_prog_delay;
extern const uint8_t rwip_rf[];
extern const uint8_t *volatile r_osi_funcs_p;
extern volatile int32_t g_bt_plf_log_level;

extern void *r_ke_malloc(uint32_t size, uint32_t heap);
extern void r_lld_per_adv_evt_canceled_cbk(void *event);
extern void r_lld_per_adv_evt_start_cbk(void *event);
extern void r_lld_per_adv_chain_construct(uint32_t activity);
extern void r_bt_rma_get_ant_by_act(uint32_t type, uint32_t activity,
                                   uint8_t *ant0, uint8_t *ant1);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern const uint8_t *r_bt_rf_coex_st_param_get(uint32_t type);
extern void r_bt_rtp_register_rule_cs_idx(uint32_t activity, uint32_t index);
extern void r_lld_per_adv_set_tx_power(uint32_t activity, uint32_t type);
extern void r_lld_aa_gen(void *address, uint32_t activity);
extern uint32_t r_lld_read_clock(void);
extern uint32_t r_sch_arb_insert(void *event);
extern void r_lld_per_adv_coex_env_reset(void *env);
extern void r_assert_err(uint32_t condition, const char *source, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t argument);
extern int ets_printf(const char *format, ...);

/* Use a separate C identifier so the required memset call is not a builtin. */
extern void *per_adv_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define B(base, off) (*(volatile uint8_t *)((uintptr_t)(base) + (off)))
#define H(base, off) (*(volatile alias_u16 *)((uintptr_t)(base) + (off)))
#define W(base, off) (*(volatile alias_u32 *)((uintptr_t)(base) + (off)))

static void per_adv_assert(uint32_t line)
{
    r_assert_err(0, PER_ADV_LC0, line);
}

static void per_adv_emi_write(uint32_t activity_offset, uint32_t field,
                              uint16_t value)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(1024);
    H(base, activity_offset + field) = value;
}

static void per_adv_coex_field(uint32_t activity, uintptr_t reg,
                               uint32_t value, unsigned shift,
                               uint32_t preserve, uint32_t index_line,
                               uint32_t check_mask, uint32_t value_line)
{
    if (activity > 11)
        per_adv_assert(index_line);

    uint32_t bits = value << shift;
    if (bits & check_mask)
        per_adv_assert(value_line);

    W(reg, 0) = (W(reg, 0) & preserve) | bits;
}

static void per_adv_program_coex(uint32_t activity, const uint8_t *cfg)
{
    uintptr_t reg = UINT32_C(0x6003132c) + activity * 4u;

    per_adv_coex_field(activity, reg, B(cfg, 1), 8,
                       0xfffff0ffu, 0x299b, 0x0000f000u, 0x299d);
    per_adv_coex_field(activity, reg, B(cfg, 0), 30,
                       0xbfffffffu, 0x294a, 0, 0);
    per_adv_coex_field(activity, reg, B(cfg, 3), 0,
                       0xfffffff0u, 0x29bb, 0xfffffff0u, 0x29bd);
    per_adv_coex_field(activity, reg, B(cfg, 2), 29,
                       0xdfffffffu, 0x295a, 0, 0);
    per_adv_coex_field(activity, reg, B(cfg, 7), 12,
                       0xffff0fffu, 0x298b, 0x000f0000u, 0x298d);
    per_adv_coex_field(activity, reg, B(cfg, 8), 4,
                       0xffffff0fu, 0x29ab, 0xffffff0fu, 0x29ad);
    per_adv_coex_field(activity, reg, B(cfg, 9), 16,
                       0xfff0ffffu, 0x297b, 0x00f00000u, 0x297d);
    per_adv_coex_field(activity, reg, H(cfg, 10), 20,
                       0xe00fffffu, 0x296a, 0xe0000000u, 0x296c);
    per_adv_coex_field(activity, reg, B(cfg, 6), 31,
                       0x7fffffffu, 0x293a, 0, 0);

    if (g_bt_plf_log_level > 2) {
        int c9 = B(cfg, 9);
        int c6 = B(cfg, 6);
        int c1 = B(cfg, 1);
        int c0 = B(cfg, 0);
        int c3 = B(cfg, 3);
        int c2 = B(cfg, 2);
        int c8 = B(cfg, 8);
        int c7 = B(cfg, 7);
        int c10 = H(cfg, 10);
        ets_printf(PER_ADV_LC2, (unsigned)activity, (void *)reg,
                   c2, c3, c0, c1, c6, c10, c7, c8, c9);
    }
}

uint8_t r_lld_per_adv_start(uint8_t activity, const void *params)
{
    const uint32_t id = activity;
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    uint8_t status = 12;
    uint8_t *env = lld_per_adv_env[id];

    if (env != NULL)
        goto log_result;

    env = r_ke_malloc(96, 0);
    lld_per_adv_env[id] = env;
    if (env == NULL) {
        per_adv_assert(1443);
        goto log_result;
    }

    uint8_t ant[2] = {0, 0};
    per_adv_memset(env, 0, 96);
    W(env, 32) = (uintptr_t)r_lld_per_adv_evt_canceled_cbk;
    W(env, 24) = (uintptr_t)r_lld_per_adv_evt_start_cbk;

    uint8_t priority = rwip_priority[18];
    B(env, 82) = activity;
    B(env, 22) = priority;
    H(env, 72) = H(params, 2);
    W(env, 64) = (uint32_t)H(params, 0) << 2;
    H(env, 58) = 10;
    B(env, 84) = B(params, 10);
    B(env, 86) = B(params, 11);

    uint8_t phy = B(params, 12);
    if (phy <= 2 || B(p_lld_env, 218) == 0)
        phy = (uint8_t)(phy - 1);
    B(env, 85) = phy;

    uint16_t param6 = H(params, 6);
    const uint8_t *lld = p_lld_env;
    H(env, 80) = param6;
    uint16_t param4 = H(params, 4);
    B(env, 47) = 0;
    B(env, 48) = 0;
    H(env, 78) = param4;
    B(env, 49) = 0;
    B(env, 50) = 0;
    B(env, 51) = 0;

    unsigned count = B(lld, 256);
    for (unsigned i = 0; i < count; ++i) {
        unsigned channel = B(lld, 219 + i);
        B(env, 47 + (channel >> 3)) |= (uint8_t)(1u << (channel & 7));
    }

    r_lld_per_adv_chain_construct(id);
    r_bt_rma_get_ant_by_act(6, id, &ant[0], &ant[1]);

    uint32_t coex = rwip_coex_cfg[2];
    uint32_t ant0 = (uint32_t)ant[0] << 7;
    uint32_t ant1 = (uint32_t)ant[1] << 6;
    if (ant0 & ~UINT32_C(0x80))
        per_adv_assert(66);
    if (ant1 & ~UINT32_C(0x40))
        per_adv_assert(67);

    uint32_t activity_offset = 90u * id;
    per_adv_emi_write(activity_offset, 0,
                      (uint16_t)(6u | ant0 | ant1 |
                                 ((coex & 1u) << 10) |
                                 ((coex & 2u) << 8) |
                                 ((coex & 4u) << 6)));

    const uint8_t *coex_params = r_bt_rf_coex_st_param_get(4);
    if (coex_params != NULL)
        per_adv_program_coex(id, coex_params);

    per_adv_emi_write(activity_offset, 22, 0xc027);
    int32_t power = (int8_t)B(env, 86);
    if (power != 127) {
        typedef uint32_t (*power_to_index_fn)(int32_t, uint32_t);
        power_to_index_fn power_to_index =
            (power_to_index_fn)(uintptr_t)W(rwip_rf, 24);
        uint32_t index = power_to_index(power, 0);
        r_bt_rtp_register_rule_cs_idx(id, index);
    }

    per_adv_emi_write(activity_offset, 24, 0);
    r_lld_per_adv_set_tx_power(id, 6);

    uint16_t map = (uint16_t)((uint16_t)B(env, 48) << 8);
    map |= B(env, 47);
    per_adv_emi_write(activity_offset, 34, map);
    map = (uint16_t)((uint16_t)B(env, 50) << 8);
    map |= B(env, 49);
    per_adv_emi_write(activity_offset, 36, map);
    per_adv_emi_write(activity_offset, 38, B(env, 51));

    r_lld_aa_gen(env + 40, id);
    typedef uint32_t (*random_fn)(void);
    random_fn random_word = (random_fn)(uintptr_t)W(r_osi_funcs_p, 136);
    uint32_t random = random_word();
    H(env, 44) = (uint16_t)random;
    B(env, 46) = (uint8_t)(random >> 16);

    per_adv_emi_write(activity_offset, 12, H(env, 40));
    per_adv_emi_write(activity_offset, 14, H(env, 42));
    per_adv_emi_write(activity_offset, 16, H(env, 44));
    per_adv_emi_write(activity_offset, 18, B(env, 46));
    per_adv_emi_write(activity_offset, 40, 0);

    uintptr_t emi = r_emi_get_mem_addr_by_offset(1024);
    uint32_t duration = W(env, 68);
    H(emi, activity_offset + 42) = 0;
    per_adv_emi_write(activity_offset, 32, (uint16_t)(duration / 625u + 1u));

    uint32_t rate = B(env, 85);
    if ((rate << 4) & ~UINT32_C(0x30))
        per_adv_assert(398);
    if ((rate << 2) & ~UINT32_C(0x0c))
        per_adv_assert(399);
    if (rate & ~UINT32_C(3))
        per_adv_assert(400);
    per_adv_emi_write(activity_offset, 4,
                      (uint16_t)((rate << 4) | (rate << 2) | rate));

    uint32_t address_flag = (B(params, 10) & 1u) << 7;
    if (id & ~UINT32_C(31))
        per_adv_assert(230);
    per_adv_emi_write(activity_offset, 2,
                      (uint16_t)(0x0800u | address_flag | id));

    uint32_t now = r_lld_read_clock();
    uint32_t delay = rwip_prog_delay;
    uint32_t interval = W(env, 64);
    uint32_t earliest = (now + delay + 1u) & clock_mask;
    if (interval == 0)
        per_adv_assert(148);

    uint32_t anchor_offset = (uint32_t)H(params, 8) << 1;
    uint32_t priority_step = rwip_priority[19];
    /* RV32 REMU returns the dividend for a zero divisor. */
    uint32_t remainder = interval != 0 ? earliest % interval : earliest;
    W(env, 8) = 0;
    W(env, 4) = (anchor_offset + interval + earliest - remainder) & clock_mask;
    H(env, 20) = (uint16_t)(0x2000u | (priority_step & 15u));

    for (unsigned remaining = 15; ; ) {
        if (r_sch_arb_insert(env) == 0) {
            B(env, 83) = 0;
            break;
        }

        uint32_t old_priority = B(env, 22);
        uint32_t retry_interval = W(env, 64);
        B(env, 22) = (uint8_t)(old_priority + priority_step);
        W(env, 4) = (W(env, 4) + retry_interval) & clock_mask;
        if (--remaining == 0) {
            per_adv_assert(1433);
            break;
        }
    }

    r_lld_per_adv_coex_env_reset(env);
    status = 0;

log_result:
    r_ble_log_internal_x1(UINT32_C(0x40040135),
                          ((uint32_t)status << 24) | (id << 16) | H(params, 0));
    return status;
}
