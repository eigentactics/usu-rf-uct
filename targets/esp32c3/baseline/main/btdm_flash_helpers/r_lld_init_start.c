/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * Links against the retained data of lld_init.o (strings exported by the
 * archive rewrite); the removed cold tail r_lld_init_start_hook.part.0 is
 * reproduced below as init_start_hook().
 *
 * This translation unit uses GCC-compatible extensions for symbol binding
 * and alias-safe, width-specific accesses on little-endian RV32 ILP32.
 */

_Static_assert(sizeof(uintptr_t) == 4, "RV32 ILP32 required");
_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__,
               "little-endian target required");

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef u16 alias_u16 __attribute__((__may_alias__));
typedef u32 alias_u32 __attribute__((__may_alias__));

extern u8 *lld_init_env;
extern u8 *p_lld_env;
extern u8 *r_osi_funcs_p;
extern const u8 rwip_priority[];
extern const u8 rwip_coex_cfg[];
extern const u8 sch_slice_params[];
extern int g_bt_plf_log_level;

/* .LC0 ("lld_init.c"), .LC1 and .LC2 (PTI log formats) of lld_init.o,
   exported by the archive rewrite. */
extern const char r_lld_init_start_lc0[] __asm__("w59_lld_init_LC0");
extern const char r_lld_init_start_lc1[] __asm__("w59_lld_init_LC1");
extern const char r_lld_init_start_lc2[] __asm__("w59_lld_init_LC2");

extern u32 r_lld_read_clock(const void *);
extern void *r_ke_malloc(u32, u32);
extern void r_lld_aa_gen(void *, u32);
extern void r_lld_init_connect_req_pack(void *, const void *);
extern u8 *r_emi_get_mem_addr_by_offset(u32);
extern u32 r_lld_ral_search(const void *, u32);
extern void r_lld_init_set_tx_power(u32, u32);
extern void r_bt_rma_get_ant_by_act(u32, u32, u8 *, u8 *);
extern const u8 *r_bt_rf_coex_st_param_get(u32);
extern u32 r_sch_arb_insert(void *);
extern void r_ble_log_internal_x2(u32, u32, u32);
extern void r_assert_err(u32, const char *, u32);
extern int ets_printf(const char *, ...);

extern void r_lld_init_evt_canceled_cbk(void);
extern void r_lld_init_evt_start_cbk(void);
/* .LC0 of lld_init.o ("lld_init.c"), exported by the archive rewrite. */
extern const char lld_init_hook_assert_file[] __asm__("w59_lld_init_LC0");
extern uintptr_t r_sdk_config_get_opts_ext(void);
extern uint32_t llm_csa_get(void);
extern void lld_rpa_renew_start(uint32_t own_addr_type);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);

/* Alternate C names keep these calls from being expanded as builtins. */
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *call_memset(void *, int, size_t) __asm__("memset");

#define B(p, n) (*(volatile u8 *)((uintptr_t)(p) + (n)))
#define H(p, n) (*(volatile alias_u16 *)((uintptr_t)(p) + (n)))
#define W(p, n) (*(volatile alias_u32 *)((uintptr_t)(p) + (n)))

/*
 * r_lld_init_start_hook for mode 0 (retail: the local cold tail
 * r_lld_init_start_hook.part.0, which the archive rewrite removes).
 */
static void init_start_hook(const void *params)
{
    const volatile unsigned char *p = params;
    uint8_t desc = (uint8_t)(9u * p[19]);
    uint32_t off = 14u * desc + 2u;
    const volatile unsigned char *opts =
        (const volatile unsigned char *)(uintptr_t)r_sdk_config_get_opts_ext();

    if (opts[24] == 0) {
        uint16_t v = *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off);
        *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off) =
            (uint16_t)(v & ~0x20u);
    }

    uint32_t csa = llm_csa_get();
    if (csa != 0) {
        uint32_t bits = (uint32_t)(uint8_t)(csa - 1u) << 5;
        if ((bits & ~0x20u) != 0)
            r_assert_err(0, lld_init_hook_assert_file, 354);
        uint16_t v = *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off);
        *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off) =
            (uint16_t)((v & ~0x20u) | bits);
    }

    lld_rpa_renew_start(p[20]);
    uint16_t word = *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off);
    r_ble_log_internal_x1(0x40020121u, ((uint32_t)desc << 16) | word);
}

static void fail(u32 line)
{
    r_assert_err(0, r_lld_init_start_lc0, line);
}

static u16 byte_pair(const u8 *p)
{
    u32 hi = B(p, 1);
    return (u16)((hi << 8) | B(p, 0));
}

static void put_emi(u32 base, u32 offset, u16 value)
{
    u8 *p = r_emi_get_mem_addr_by_offset(base);
    H(p, offset) = value;
}

static u16 get_emi(u32 base, u32 offset)
{
    const u8 *p = r_emi_get_mem_addr_by_offset(base);
    return H(p, offset);
}

static void update_desc(u32 offset, u16 keep, u16 bits)
{
    u16 old = get_emi(0x1400, offset);
    put_emi(0x1400, offset, (u16)((old & keep) | bits));
}

static void pack_request(u8 *work, const u8 *record, u32 offset)
{
    H(work, 10) = H(record, 0);
    H(work, 12) = H(record, 4);
    H(work, 14) = H(record, 6);
    r_lld_init_connect_req_pack(work + 24, work);
    u8 *dst = r_emi_get_mem_addr_by_offset(offset);
    call_memcpy(dst, work + 24, 22);
}

static int make_event(u8 *env, const u8 *input, u32 index, int coded)
{
    u8 *event = r_ke_malloc(84, 0);
    W(env, coded ? 4 : 0) = (uintptr_t)event;
    if (!event) {
        fail(coded ? 1885 : 1788);
        return 0;
    }

    call_memset(event, 0, 84);
    W(event, 32) = (uintptr_t)r_lld_init_evt_canceled_cbk;
    W(event, 24) = (uintptr_t)r_lld_init_evt_start_cbk;
    B(event, 22) = B(rwip_priority, 6);

    const u8 *param = input + index * 12;
    u32 window = H(param, 26);
    u32 limit = H(sch_slice_params, 4);
    u32 duration = window * 1250;
    W(event, 16) = duration < limit ? duration : limit;
    H(event, 20) = 0x6000 | (B(rwip_priority, 7) & 15);
    u16 interval = H(param, 24);
    H(event, 46) = window;
    W(event, 36) = window;
    H(event, 44) = interval;

    if (coded) {
        B(event, 48) = 3;
        B(event, 81) = 1;
        B(event, 62) = 1;
        B(event, 60) = 127;
        B(event, 82) = 10;
    } else {
        B(event, 60) = 127;
        B(event, 62) = 1;
        B(event, 82) = B(input, 19);
    }

    u8 *record = env + (coded ? 32 : 12);
    H(record, 0) = H(param, 28);
    H(record, 2) = H(param, 30);
    H(record, 4) = H(param, 32);
    u16 last = H(param, 34);
    if (coded) {
        B(record, 8) = index;
        H(record, 6) = last;
    } else {
        B(record, 8) = 0;
        H(record, 6) = last;
    }
    B(env, 43) |= coded ? 2 : 1;
    return 1;
}

static void configure_event_coex(u32 activity, const u8 *q)
{
    static const struct {
        u8 offset, shift;
        u16 index_line, value_line;
        u32 keep, invalid_bits;
    } fields[] = {
        {  1,  8, 0x299b, 0x299d, 0xfffff0ffu, 0x0000f000u },
        {  0, 30, 0x294a,      0, 0xbfffffffu, 0           },
        {  3,  0, 0x29bb, 0x29bd, 0xfffffff0u, 0x000000f0u },
        {  2, 29, 0x295a,      0, 0xdfffffffu, 0           },
        {  7, 12, 0x298b, 0x298d, 0xffff0fffu, 0x000f0000u },
        {  8,  4, 0x29ab, 0x29ad, 0xffffff0fu, 0xffffff0fu },
        {  9, 16, 0x297b, 0x297d, 0xfff0ffffu, 0x00f00000u },
        { 10, 20, 0x296a, 0x296c, 0xe00fffffu, 0xe0000000u },
        {  6, 31, 0x293a,      0, 0x7fffffffu, 0           }
    };
    uintptr_t reg = 0x6003132cu + activity * 4;

    for (size_t i = 0; i < sizeof(fields) / sizeof(fields[0]); ++i) {
        u32 off = fields[i].offset;
        u32 value = off == 10 ? H(q, off) : B(q, off);
        if (activity > 11)
            fail(fields[i].index_line);
        value <<= fields[i].shift;
        if (value & fields[i].invalid_bits)
            fail(fields[i].value_line);
        W(reg, 0) = (W(reg, 0) & fields[i].keep) | value;
    }

    if (g_bt_plf_log_level > 2) {
        u32 q9 = B(q, 9);
        u32 q6 = B(q, 6);
        u32 q1 = B(q, 1);
        u32 q0 = B(q, 0);
        u32 q3 = B(q, 3);
        u32 q2 = B(q, 2);
        u32 q8 = B(q, 8);
        u32 q7 = B(q, 7);
        u32 q10 = H(q, 10);
        ets_printf(r_lld_init_start_lc1, activity, reg,
                   q2, q3, q0, q1, q6, q10, q7, q8, q9);
    }
}

static void configure_event(const u8 *input, u8 *env, u8 *event,
                            u16 descriptor, u16 ral, u32 privacy,
                            u32 address_flag, u8 *ant)
{
    u32 activity = B(event, 82);
    u32 off = activity * 90;
    u32 action = (u8)(B(input, 17) + 14);
    r_lld_init_set_tx_power(activity, action);

    put_emi(0x400, off + 34, H(env, 12));
    put_emi(0x400, off + 56, H(env, 22));
    put_emi(0x400, off + 60, H(env, 32));
    put_emi(0x400, off + 28, descriptor);
    put_emi(0x400, off + 52, descriptor);

    r_bt_rma_get_ant_by_act(action, activity, ant, ant + 1);
    u32 tx_ant = B(ant, 0);
    u32 rx_ant = B(ant, 1);
    u32 coex = B(rwip_coex_cfg, 4);
    if (tx_ant & ~1u)
        fail(65);
    if (rx_ant & ~1u)
        fail(66);

    put_emi(0x400, off, (u16)(action | (tx_ant << 8) | (rx_ant << 7) |
                             ((coex & 1) << 10) | ((coex & 2) << 8) |
                             ((coex & 4) << 3)));
    put_emi(0x400, off + 12, 0xbed6);
    put_emi(0x400, off + 14, 0x8e89);
    put_emi(0x400, off + 16, 0x5555);
    put_emi(0x400, off + 18, 0x0055);
    put_emi(0x400, off + 70, 0);

    u32 control = (u32)B(input, 22) << 8;
    control |= (u32)B(input, 60) << 6;
    control |= address_flag | ((u32)B(env, 74) << 1) | privacy;
    put_emi(0x400, off + 20, (u16)control);

    if (B(env, 74))
        put_emi(0x400, off + 44, ral);
    if (!B(input, 22) && !B(env, 74)) {
        for (u32 i = 0; i < 6; i += 2)
            put_emi(0x400, off + 44 + i, byte_pair(input + 6 + i));
        put_emi(0x400, off + 50, B(input, 21) & 1);
    }

    put_emi(0x400, off + 22, 0x8027);
    put_emi(0x400, off + 40, 0);
    put_emi(0x400, off + 42, 0);
    u32 local_type = (B(input, 20) & 1u) << 7;
    if (activity > 31)
        fail(230);
    put_emi(0x400, off + 2, (u16)(0x0800 | local_type | activity));

    for (u32 i = 0; i < 6; i += 2)
        put_emi(0x400, off + 6 + i, byte_pair(input + i));

    u32 mode = B(event, 48);
    if (mode & ~3u)
        fail(399);
    if (mode & ~3u)
        fail(400);
    put_emi(0x400, off + 4, (u16)(0x2000 | (mode << 2) | mode));

    put_emi(0x400, off + 32, H(event, 36));
    u16 window = (u16)W(event, 36);
    if (window & 0x8000)
        fail(1195);

    u8 *em = r_emi_get_mem_addr_by_offset(0x400);
    u32 coex_action = B(input, 17) + 9;
    H(em, off + 26) = window | 0x8000;
    const u8 *q = r_bt_rf_coex_st_param_get(coex_action);
    if (q)
        configure_event_coex(activity, q);
}

static void configure_descriptor(const u8 *input, u32 off)
{
    update_desc(off + 2, 0xfff0, 5);
    put_emi(0x1400, off + 4, 0x7400);
    update_desc(off + 2, 0x00ff, 0x2200);
    update_desc(off, 0x8000, 0);
    put_emi(0x1400, off + 2, (u16)(0x2225 | ((B(input, 21) & 1) << 7)));
    update_desc(off, 0x7fff, 0);

    const u8 *q = r_bt_rf_coex_st_param_get(B(input, 17) + 9);
    if (!q)
        return;

    if (g_bt_plf_log_level > 2) {
        u32 q5 = B(q, 5);
        u32 q4 = B(q, 4);
        ets_printf(r_lld_init_start_lc2, q4, q5);
    }
    u32 high = (u32)B(q, 5) << 8;
    if (high & 0xf000)
        fail(831);
    update_desc(off + 10, 0xf0ff, (u16)high);
    u16 top = (u16)((u32)B(q, 4) << 12);
    update_desc(off + 10, 0xefff, top);
}

u32 r_lld_init_start(const void *parameters)
{
    const u8 *input = parameters;
    u32 result = 12;
    u32 initial_activity = B(input, 19);
    u32 clock = r_lld_read_clock(input);
    typedef u32 (*osi_slot_fn)(u32);
    osi_slot_fn slot = (osi_slot_fn)(uintptr_t)W(r_osi_funcs_p, 136);
    u32 seed = slot(clock);

    if (lld_init_env)
        goto done;

    u8 *env = r_ke_malloc(92, 0);
    lld_init_env = env;
    if (!env) {
        fail(0x844);
        goto done;
    }

    call_memset(env, 0, 92);
    B(env, 44) = B(input, 19);
    B(env, 50) = B(input, 20);
    B(env, 51) = B(input, 21);
    B(env, 79) = B(input, 22);
    call_memcpy(env + 62, input, 6);
    call_memcpy(env + 68, input + 6, 6);
    call_memcpy(env + 45, input + 12, 5);
    r_lld_aa_gen(env + 52, B(input, 19));

    seed &= 0x00ffffffu;
    B(env, 58) = seed >> 16;
    H(env, 56) = seed;
    B(env, 59) = 2;
    u32 hop = seed % 12 + 5;
    B(env, 60) = hop;
    u32 sca = B(p_lld_env, 214);
    B(env, 61) = sca;

    _Alignas(4) u8 work[124];
    call_memcpy(work, env + 52, 4);
    call_memcpy(work + 4, env + 56, 3);
    B(work, 7) = 2;
    H(work, 8) = 0;
    call_memcpy(work + 16, input + 12, 5);

    u16 p0 = H(input, 28);
    u16 p1 = H(input, 30);
    u16 p2 = H(input, 32);
    u16 p3 = H(input, 34);
    B(work, 21) = hop | (sca << 5);
    for (u32 off = 12; off != 42; off += 10) {
        H(env, off) = p0;
        H(env, off + 2) = p1;
        H(env, off + 4) = p2;
        H(env, off + 6) = p3;
        B(env, off + 8) = 0;
    }

    u32 index = 0;
    if (B(input, 18) & 1)
        index = make_event(env, input, 0, 0);
    pack_request(work, env + 12, 0x7400);

    if (B(input, 18) & 2) {
        const u8 *param = input + index * 12;
        H(env, 22) = H(param, 28);
        H(env, 24) = H(param, 30);
        u16 latency = H(param, 32);
        u16 timeout = H(param, 34);
        B(env, 30) = index++;
        H(env, 26) = latency;
        H(env, 28) = timeout;
    }
    pack_request(work, env + 22, 0x7422);

    if (B(input, 18) & 4)
        make_event(env, input, index, 1);
    pack_request(work, env + 32, 0x7444);
    B(env, 42) = B(input, 17);

    u16 ral = 0;
    u32 privacy = 0;
    if ((B(input, 20) & 2) || B(input, 60)) {
        privacy = 1;
        if (!B(input, 22)) {
            u32 entry = r_lld_ral_search(input + 6, B(input, 21));
            if (entry <= 9)
                ral = (u16)(0x0c60 + entry * 52);
            else
                privacy = 0;
        }
    }

    u32 address_flag = (B(input, 20) << 1) & 4;
    u32 descriptor_off = (u8)(initial_activity * 9) * 14u;
    B(env, 74) = ral != 0;

    u8 ant[2];
    for (u32 off = 0; off < 8; off += 4) {
        B(ant, 0) = 0;
        B(ant, 1) = 0;
        u8 *event = (u8 *)(uintptr_t)W(env, off);
        if (event)
            configure_event(input, env, event, (u16)(0x1400 + descriptor_off),
                            ral, privacy, address_flag, ant);
    }

    configure_descriptor(input, descriptor_off);
    W(env, 8) = 0;

    for (u32 off = 0; off < 8; off += 4) {
        u8 *event = (u8 *)(uintptr_t)W(env, off);
        if (!event)
            continue;
        W(event, 4) = clock;
        W(event, 40) = clock;
        if (r_sch_arb_insert(event) == 0) {
            u32 window = H(event, 46);
            B(event, 80) = 0;
            clock = (clock + window * 2) & 0x0fffffffu;
        } else {
            fail(0x83a);
        }

        u32 activity = B(event, 82);
        u32 low = get_emi(0x400, activity * 90 + 20);
        activity = B(event, 82);
        const u8 *em = r_emi_get_mem_addr_by_offset(0x400);
        u32 log_activity = B(event, 82);
        u32 high = H(em, activity * 90 + 44);
        result = 0;
        r_ble_log_internal_x2(0x4001012b, (high << 16) | low, log_activity);
    }

done:
    init_start_hook(input);
    return result;
}
