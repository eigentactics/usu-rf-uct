/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *volatile lld_con_env[];

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uint32_t r_co_nb_good_le_channels(const unsigned char *map);
extern uint32_t r_lld_cca_chan_sel_1(uint32_t arg0, uint32_t arg1,
                                    uint32_t arg2, const unsigned char *map,
                                    uint32_t count);
extern uint32_t r_lld_cca_chan_sel_2(uint32_t arg0, uint32_t arg1,
                                    const unsigned char *map, uint32_t count);
extern void r_ble_log_internal_x4(uint32_t tag, uint32_t word1,
                                  uint32_t word2, uint32_t word3,
                                  uint32_t word4);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t word);
extern uint32_t r_lld_con_terminate_max_evt_update(uint32_t link_id,
                                                   uint32_t flag);
extern const unsigned char *r_sdk_config_get_opts_ext(void);
extern void r_lld_cca_con_evt_end_handle(void);
extern void r_lld_con_frm_isr(uint32_t link_id, uint32_t arg1, uint32_t arg2);
extern uint32_t ble_con_evt_status_update(uint32_t link_id, uint32_t status);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t read_u8(const unsigned char *base, uint32_t offset)
{
    return *(const volatile unsigned char *)(base + offset);
}

static inline uint32_t read_u16(const unsigned char *base, uint32_t offset)
{
    return *(const volatile alias_u16 *)(base + offset);
}

static inline uint32_t read_u32(const unsigned char *base, uint32_t offset)
{
    return *(const volatile alias_u32 *)(base + offset);
}

static inline uint32_t emi_read_u16(uint32_t offset)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
    return *(const volatile alias_u16 *)(base + offset);
}

uint32_t r_lld_con_frm_isr_eco(uint32_t link_id, uint32_t arg1, uint32_t arg2)
{
    unsigned char *volatile *slot = &lld_con_env[link_id];
    const unsigned char *env = *slot;

    if (env != 0) {
        uint32_t record = 90u * read_u8(env, 142u);
        (void)emi_read_u16(record + 22u);

        uint32_t first = emi_read_u16(record + 4u);
        uint32_t second = emi_read_u16(record + 4u);
        uint32_t header = ((first << 2) & 0x30u) | (second & 3u);

        uint32_t high = emi_read_u16(record + 14u);
        uint32_t low = emi_read_u16(record + 12u);
        uint32_t access_address = (high << 16) | low;

        _Alignas(4) struct {
            uint16_t first;
            uint16_t second;
            uint8_t last;
        } channel_map;
        channel_map.first = (uint16_t)emi_read_u16(record + 34u);
        channel_map.second = (uint16_t)emi_read_u16(record + 36u);
        channel_map.last = (uint8_t)emi_read_u16(record + 38u);

        const unsigned char *map = (const unsigned char *)&channel_map;
        uint32_t count = r_co_nb_good_le_channels(map);
        uint32_t channel;

        if (read_u16(env, 132u) & 0x200u) {
            uint32_t sel_arg2 = read_u16(env, 114u);
            uint32_t sel_arg1 = read_u8(env, 141u);
            uint32_t sel_arg0 = read_u8(env, 128u);
            channel = r_lld_cca_chan_sel_1(sel_arg0, sel_arg1, sel_arg2, map,
                                           count);
        } else {
            uint32_t sel_high = emi_read_u16(record + 14u);
            uint32_t sel_low = emi_read_u16(record + 12u);
            uint32_t sel_arg0 = emi_read_u16(record + 80u);
            channel = r_lld_cca_chan_sel_2(sel_arg0, sel_high ^ sel_low,
                                          map, count);
        }

        uint32_t flags = read_u16(env, 132u);
        uint64_t ticks;
        if ((flags & 0x101u) == 0x101u) {
            uint32_t clock = read_u32(env, 84u);
            uint32_t raw = read_u16(env, 110u);
            int32_t correction = (int32_t)(raw ^ 0x8000u) - 0x8000;
            ticks = (uint64_t)clock * 625u + (uint64_t)correction;
        } else {
            uint32_t clock = read_u32(env, 4u);
            uint32_t offset = read_u32(env, 8u);
            ticks = (uint64_t)clock * 625u + offset;
        }

        uint32_t packed = read_u8(env, 142u) | (arg2 << 8)
                        | (channel << 16) | (header << 24);
        uint32_t event_word = read_u16(env, 124u);
        r_ble_log_internal_x4(0x40430001u, access_address,
                              (uint32_t)(ticks >> 1), event_word, packed);
    }

    uint32_t control = emi_read_u16(90u * link_id);
    r_ble_log_internal_x1(0x404300fcu, (link_id << 16) | (control & 31u));

    /* Reload the slot: the preceding calls may have changed it. */
    env = *slot;
    uint32_t terminate = r_lld_con_terminate_max_evt_update(
        link_id, (read_u16(env, 132u) >> 8) & 1u);
    if (terminate != 0u)
        return terminate;

    const unsigned char *opts = r_sdk_config_get_opts_ext();
    if (read_u8(opts, 25u) == 2u)
        r_lld_cca_con_evt_end_handle();

    r_lld_con_frm_isr(link_id, arg1, arg2);
    return ble_con_evt_status_update(link_id, 0u);
}
