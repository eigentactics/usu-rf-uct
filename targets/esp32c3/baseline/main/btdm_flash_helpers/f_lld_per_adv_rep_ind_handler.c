/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * Target: ESP32-C3, RV32IMC, little-endian ILP32.
 *
 * The two object-local relocations are not resolvable from a separate
 * translation unit as-is. When integrating this replacement, expose
 * llm_scan.o's .LANCHOR0 and .LC0 as link-visible aliases named
 * llm_scan_per_adv_anchor0 and llm_scan_per_adv_assert_lc0, respectively.
 */
extern const volatile uint8_t llm_scan_per_adv_anchor0[] __asm__("w59_llm_scan_LANCHOR0");
extern const char llm_scan_per_adv_assert_lc0[] __asm__("w59_llm_scan_LC0");

extern uint8_t *volatile p_llm_env;
extern const uint8_t co_rate_to_phy[];

typedef void (*coex_callback)(uint32_t, uint32_t, uint32_t);
struct coex_hooks {
    coex_callback volatile first;
};
extern struct coex_hooks *volatile bt_rf_coex_hooks_p;

extern void r_ble_util_buf_rx_free(uint16_t, void *);
extern void r_ke_msg_free(void *);
extern void r_lld_scan_create_sync_cancel(uint8_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern void r_sch_plan_set_hack(void *);
extern void r_sch_plan_rem(void *);
extern uint32_t r_llm_dev_list_search(const void *, uint8_t);
extern void r_lld_per_adv_list_rem(uint32_t, const void *, uint8_t, uint16_t);
extern void *r_ke_msg_alloc(uint16_t, uint16_t, uint16_t, uint16_t);
extern void r_hci_send_2_host(void *);
extern void r_lld_sync_ch_map_update(uint8_t, const void *, uint16_t);
extern void r_ke_msg_send(void *);

/* Use a distinct C identifier so fixed-size copies remain external calls. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef int16_t alias_i16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(p, o)  (*(volatile uint8_t *)((p) + (o)))
#define U16(p, o) (*(volatile alias_u16 *)((p) + (o)))
#define I16(p, o) (*(volatile alias_i16 *)((p) + (o)))
#define U32(p, o) (*(volatile alias_u32 *)((p) + (o)))

static inline uint8_t *activity_at(uint32_t offset)
{
    uint8_t *env = p_llm_env;
    return (uint8_t *)(uintptr_t)(U32(env, 8) + offset);
}

static inline uint32_t rv32_remu(uint32_t dividend, uint32_t divisor)
{
    /* REMU yields the dividend when the divisor is zero. */
    return divisor ? dividend % divisor : dividend;
}

static inline void assert_interval(void)
{
    r_assert_err(0, llm_scan_per_adv_assert_lc0, 148);
}

int f_lld_per_adv_rep_ind_handler(uint16_t msgid, const void *param,
                                 uint16_t dest_id, uint16_t src_id)
{
    (void)msgid;
    (void)dest_id;
    (void)src_id;

    uint8_t *ind = (uint8_t *)(uintptr_t)param;
    const uint8_t id = U8(ind, 0);
    const uint32_t offset = 68u * id;
    uint8_t *act = activity_at(offset);

    if (U8(act, 64) == 14) {
        if (llm_scan_per_adv_anchor0[0] == id)
            goto release_rx;

        uint32_t pending = U32(act, 0);
        uint8_t addr_type = U8(act, 65);
        const uint8_t *addr = act + 4;

        r_ke_msg_free((void *)(uintptr_t)(pending - 12u));
        U32(activity_at(offset), 0) = 0;
        r_lld_scan_create_sync_cancel(id);

        act = activity_at(offset);
        U8(act, 64) = 15;
        U16(act, 42) = 255;
        r_ble_log_internal_x1(0x404e021du, 0xf00u | id);

        struct coex_hooks *hooks = bt_rf_coex_hooks_p;
        if (hooks) {
            coex_callback callback = hooks->first;
            if (callback) {
                callback(id, 5, 1);
                bt_rf_coex_hooks_p->first(id, 6, 0);
            }
        }

        uint8_t *env = p_llm_env;
        uint32_t interval = 2u * U16(ind, 4);
        act = (uint8_t *)(uintptr_t)(U32(env, 8) + offset);
        uint32_t report_slot = U16(ind, 6);
        U32(act, 20) = report_slot;
        U32(act, 16) = interval;
        U32(act, 24) = 2;
        U32(act, 28) = 2;
        U16(act, 32) = id;
        U32(act, 36) = 0;
        U8(act, 34) = 0;

        uint32_t phase = report_slot - 1u + interval;
        if (!interval)
            assert_interval();
        phase = rv32_remu(phase, interval);
        U32(act, 24) += 3u;
        U32(act, 28) += 3u;
        U32(act, 20) = phase;
        r_sch_plan_set_hack(act + 12);

        uint32_t index = r_llm_dev_list_search(addr, addr_type);
        if (index <= 11u && (U8(p_llm_env, 45u + 10u * index) & 4u)) {
            uint16_t mask = (uint16_t)(1u << (U8(ind, 2) & 31u));
            r_lld_per_adv_list_rem(index, addr, addr_type, mask);
        }

        uint8_t *evt = r_ke_msg_alloc(0x1104, 0, 62, 18);
        U16(evt, 0) = 14;
        U16(evt, 2) = id;
        uint8_t sid = U8(ind, 2);
        U8(evt, 5) = addr_type;
        U8(evt, 4) = sid;
        copy_bytes(evt + 6, addr, 6);
        U8(evt, 12) = co_rate_to_phy[U8(ind, 1)];
        U16(evt, 14) = U16(ind, 4);
        U8(evt, 16) = U8(ind, 10);
        r_hci_send_2_host(evt);
    }

    if (U8(activity_at(offset), 64) == 15) {
        uint8_t remaining = U8(ind, 14);
        uint8_t data_offset = U8(ind, 24);

        do {
            uint8_t chunk = remaining > 247u ? 247u : remaining;
            uint8_t *evt = r_ke_msg_alloc(0x1104, 0, 62, 256);

            U8(evt, 0) = 15;
            U16(evt, 2) = id;
            U8(evt, 4) = U8(ind, 11);
            uint8_t *env = p_llm_env;
            uint8_t raw_rssi = U8(ind, 12);
            int correction = I16(env, 200);
            U8(evt, 6) = 255;
            U8(evt, 5) = (uint8_t)(raw_rssi + correction / 10);
            U8(evt, 7) = remaining > 247u ? 1u : U8(ind, 13);
            U8(evt, 8) = chunk;
            uint32_t rx_base = U32(ind, 20);
            copy_bytes(evt + 9, (const void *)(uintptr_t)(rx_base + data_offset),
                       chunk);
            r_hci_send_2_host(evt);

            remaining = (uint8_t)(remaining - chunk);
            data_offset = (uint8_t)(data_offset + chunk);
        } while (remaining);

        act = activity_at(offset);
        uint32_t interval = U32(act, 16);
        uint32_t phase = U32(act, 20);
        if (!interval)
            assert_interval();

        uint32_t report_slot = U16(ind, 6);
        if (report_slot < U32(act, 16) &&
            report_slot != rv32_remu(phase + 1u, interval)) {
            uint8_t *plan = act + 12;
            r_sch_plan_rem(plan);
            report_slot = U16(ind, 6);
            interval = U32(act, 16);
            phase = report_slot - 1u + interval;
            if (!interval)
                assert_interval();
            U32(act, 20) = rv32_remu(phase, interval);
            r_sch_plan_set_hack(plan);
        }

        if (U8(ind, 25) != 0) {
            uint8_t pos = 0;
            uint8_t map_updated = 0;
            uint8_t end;
            _Alignas(4) uint8_t channel_map[5];

            while (pos < (end = U8(ind, 25))) {
                uint32_t rx_base = U32(ind, 20);
                uint8_t acad_offset = U8(ind, 26);
                uint8_t *field =
                    (uint8_t *)(uintptr_t)(rx_base + acad_offset + pos);
                uint8_t len = U8(field, 0);
                uint8_t type = U8(field, 1);

                if (!map_updated && type == 40u) {
                    uint8_t start = (uint8_t)(acad_offset + pos);
                    const void *map_src = (const void *)(uintptr_t)
                        (rx_base + (uint8_t)(start + 2u));
                    copy_bytes(channel_map, map_src, sizeof channel_map);
                    uint8_t *instant_src = (uint8_t *)(uintptr_t)
                        (rx_base + (uint8_t)(start + 7u));
                    r_lld_sync_ch_map_update(id, channel_map,
                                             U16(instant_src, 0));
                    map_updated = 1;
                } else {
                    act = activity_at(offset);
                    uint16_t recipient = U16(act, 42);
                    if (recipient != 255u && U8(act, 41) == type &&
                        (int)len < (int)end - (int)pos) {
                        uint8_t *msg =
                            r_ke_msg_alloc(1, recipient, 0, (uint16_t)(len + 7u));
                        U8(msg, 3) = type;
                        U8(msg, 2) = 0;
                        uint16_t event_counter = U16(ind, 8);
                        uint32_t payload_len = (uint32_t)len - 1u;
                        U8(msg, 6) = (uint8_t)payload_len;
                        U16(msg, 0) = id;
                        rx_base = U32(ind, 20);
                        U16(msg, 4) = event_counter;
                        acad_offset = U8(ind, 26);
                        copy_bytes(msg + 7, (const void *)(uintptr_t)
                                   (rx_base + 2u + acad_offset + pos),
                                   payload_len);
                        r_ke_msg_send(msg);
                    }
                }

                pos = (uint8_t)(pos + len + 1u);
            }
        }
    }

release_rx:
    if (U8(ind, 14) != 0 || U8(ind, 25) != 0) {
        uint32_t rx_base = U32(ind, 20);
        uint16_t handle = U16(ind, 16);
        r_ble_util_buf_rx_free(handle, (void *)(uintptr_t)rx_base);
    }
    return 0;
}
