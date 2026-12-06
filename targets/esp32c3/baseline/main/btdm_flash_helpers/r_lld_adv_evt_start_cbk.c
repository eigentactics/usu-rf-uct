/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x3(uint32_t tag, uint32_t arg1,
                                 uint32_t arg2, uint32_t arg3);
extern uintptr_t r_sdk_config_get_opts_ext(void);
extern uint32_t r_assert_err(uint32_t condition, const char *file,
                             uint32_t line);
extern void r_lld_adv_sync_info_set(uint32_t activity);
extern void r_lld_adv_set_tx_power(uint32_t activity, uint32_t power);
extern void r_lld_adv_dynamic_pti_process(void *event, uint32_t arg1,
                                        uint32_t sync_updated);
extern void r_bt_rma_get_ant_by_act(uint32_t power, uint32_t activity,
                                    uint8_t *ant7, uint8_t *ant6);
extern void r_lld_adv_frm_cbk(void);
extern uint32_t r_sch_prog_push(void *request);
extern void *volatile p_lld_env;
extern const volatile uint8_t rwip_priority[];

/* The listing does not contain the bytes at .LC0. Override if available. */
#ifndef LLD_ADV_ASSERT_FILE
#define LLD_ADV_ASSERT_FILE "lld_adv.c"
#endif

typedef uint16_t adv_u16 __attribute__((__may_alias__));
typedef uint32_t adv_u32 __attribute__((__may_alias__));

static uint32_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static uint32_t load16(uintptr_t addr)
{
    return *(const volatile adv_u16 *)addr;
}

static uint32_t load32(uintptr_t addr)
{
    return *(const volatile adv_u32 *)addr;
}

static void store16(uintptr_t addr, uint32_t value)
{
    *(volatile adv_u16 *)addr = (uint16_t)value;
}

static void put32(uint8_t *dst, uint32_t value)
{
    memcpy(dst, &value, sizeof value);
}

static void set_control_field(uint32_t control, uint32_t mask,
                              uint32_t bits, uint32_t assert_line)
{
    if ((bits & ~mask) != 0)
        (void)r_assert_err(0, LLD_ADV_ASSERT_FILE, assert_line);

    uintptr_t base = r_emi_get_mem_addr_by_offset(0x400);
    uint32_t old = load16(base + control);
    base = r_emi_get_mem_addr_by_offset(0x400);
    store16(base + control, (old & ~mask) | bits);
}

uint32_t r_lld_adv_evt_start_cbk(void *event)
{
    if (event == 0)
        return r_assert_err(0, LLD_ADV_ASSERT_FILE, 2459);

    const uintptr_t e = (uintptr_t)event;
    const uint32_t activity = load8(e + 135);
    const uint32_t control = activity * 90u;
    uintptr_t base = r_emi_get_mem_addr_by_offset(0x400);
    uint32_t log_hi = load32(e + 8);
    uint32_t log_time = load32(e + 4);
    uint32_t power = load16(base + control) & 31u;
    r_ble_log_internal_x3(0x404000eau, log_time,
                         (log_hi << 16) | power, activity);

    uint32_t sync_updated = 0;
    if ((load16(e + 116) & 19u) == 0 &&
        load32(e + 104) != 0 &&
        load8(e + 148) == 0 &&
        load8(e + 149) == 0) {
        uintptr_t opts = r_sdk_config_get_opts_ext();
        if (load8(opts + 24) == 0)
            (void)r_assert_err(0, LLD_ADV_ASSERT_FILE, 2388);
        uint32_t sync_activity = load8(e + 135);
        sync_updated = 1;
        r_lld_adv_sync_info_set(sync_activity);
    }

    uint32_t deadline = load32(e + 88);
    if (deadline != UINT32_MAX) {
        uint32_t delta = deadline - load32(e + 4);
        base = r_emi_get_mem_addr_by_offset(0x400);
        store16(base + control + 32u, (delta << 15) >> 16);
    }

    uint32_t remainder = 0;
    if (load8(e + 149) != 0) {
        uint32_t subevent = (load8(e + 135) * 9u) & 0xffu;
        uint32_t start = load32(e + 4);
        uint32_t aux_start = load32(e + 56);
        uint32_t product = ((aux_start - start) & 0x0fffffffu) * 625u;
        uint32_t time = (product >> 1) + load16(e + 122) * 30u;
        uint32_t units = 0;
        uint32_t count = 0;

        if (time <= 0x257ed4u) {
            units = time > 0x3bfc3u;
            uint32_t divisor = units ? 300u : 30u;
            count = (uint16_t)(time / divisor);
            remainder = time % divisor;
        }

        uintptr_t env = (uintptr_t)p_lld_env;
        uint32_t channel = load8(e + 145);
        uint32_t flag = load16(env + 212) < 51u;
        if ((channel & ~63u) != 0)
            (void)r_assert_err(0, LLD_ADV_ASSERT_FILE, 688);

        base = r_emi_get_mem_addr_by_offset(0x1400);
        uint32_t entry = subevent * 14u;
        store16(base + entry + 8u,
                channel | (flag << 6) | (units << 7) |
                ((count & 0xffu) << 8));

        uint32_t phy = load8(e + 144) << 5;
        if ((phy & ~224u) != 0)
            (void)r_assert_err(0, LLD_ADV_ASSERT_FILE, 796);

        base = r_emi_get_mem_addr_by_offset(0x1400);
        store16(base + entry + 10u, (count >> 8) | phy);
    }

    r_lld_adv_set_tx_power(activity, power);
    r_lld_adv_dynamic_pti_process(event, 0, sync_updated);

    /* The second antenna output shares the first byte of the later request. */
    _Alignas(4) uint8_t scratch[36];
    uint8_t *req = scratch + 4;
    r_bt_rma_get_ant_by_act(power, activity, req - 1, req);

    set_control_field(control, 0x80u, (uint32_t)req[-1] << 7, 130);
    set_control_field(control, 0x40u, (uint32_t)req[0] << 6, 142);

    void (*frame_callback)(void) = r_lld_adv_frm_cbk;
    memcpy(req, &frame_callback, sizeof frame_callback);
    put32(req + 4, load32(e + 4));
    uint32_t duration = load32(e + 16);
    put32(req + 8, remainder << 1);
    req[24] = (uint8_t)activity;
    put32(req + 12, duration);
    uint8_t event_flags = (uint8_t)load8(e + 22);
    put32(req + 16, activity);
    req[21] = 0;
    req[20] = event_flags;
    uint8_t priority = rwip_priority[16];
    req[26] = 0;
    req[28] = 0;
    req[22] = priority;
    req[23] = 15;
    req[25] = 0;

    uint32_t result = r_sch_prog_push(req);
    *(volatile uint8_t *)(e + 137) = 1;
    return result;
}
