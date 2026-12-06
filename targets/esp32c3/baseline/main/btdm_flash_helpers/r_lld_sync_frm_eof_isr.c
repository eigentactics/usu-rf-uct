/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern unsigned char *lld_sync_env[];
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern uint32_t r_co_nb_good_le_channels(const uint8_t *channel_map);
extern void r_ble_log_internal_x4(uint32_t tag, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3,
                                  uint32_t arg4);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t arg1);
extern void r_sch_arb_remove(void *element, uint32_t flag);
extern void r_lld_sync_trunc_ind(uint32_t id);
extern void r_lld_sync_process_pkt_rx(uint32_t id);
extern uint32_t r_lld_sync_cleanup(uint32_t id, uint32_t reason);
extern uint32_t r_lld_sync_sched(uint32_t id, uint32_t status);
extern uint32_t r_assert_err(const char *condition, const char *file, uint32_t line);
/* .LC0 of lld_sync.o (the source file name), exported by the archive rewrite. */
extern const char lld_sync_assert_file[] __asm__("w59_lld_sync_LC0");

static volatile uint16_t *emi_halfword(uint32_t offset)
{
    return (volatile uint16_t *)
        (r_emi_get_mem_addr_by_offset(1024u) + (uintptr_t)offset);
}

static uint8_t env_byte(const unsigned char *p)
{
    return *(const volatile unsigned char *)p;
}

static uint32_t env_word(const unsigned char *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t env_halfword(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static int16_t env_signed_halfword(const unsigned char *p)
{
    int16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

uint32_t r_lld_sync_frm_eof_isr(uint32_t id, uint32_t unused, uint32_t status)
{
    (void)unused;

    unsigned char *env = lld_sync_env[id];
    if (env == 0)
        return r_assert_err(0, lld_sync_assert_file, 1096);

    uint32_t index = env_byte(env + 85);
    uint32_t offset = 90u * index;

    uint32_t field22 = *emi_halfword(offset + 22u) & 63u;
    uint32_t field4_first = *emi_halfword(offset + 4u);
    uint32_t field4_second = *emi_halfword(offset + 4u);
    uint32_t field4 = ((field4_first << 2) & 48u) | (field4_second & 3u);

    uint32_t word_hi = *emi_halfword(offset + 14u);
    uint32_t word_lo = *emi_halfword(offset + 12u);
    uint32_t word = (word_hi << 16) | word_lo;

    _Alignas(8) uint8_t channel_map[5];
    uint16_t map_low = *emi_halfword(offset + 34u);
    memcpy(channel_map, &map_low, sizeof map_low);
    uint16_t map_high = *emi_halfword(offset + 36u);
    memcpy(channel_map + 2, &map_high, sizeof map_high);
    channel_map[4] = (uint8_t)*emi_halfword(offset + 38u);
    (void)r_co_nb_good_le_channels(channel_map);

    uint64_t ticks;
    if (env_byte(env + 100) != 0) {
        uint32_t coarse = env_word(env + 68);
        int16_t fine = env_signed_halfword(env + 72);
        ticks = UINT64_C(625) * coarse + (uint64_t)(int64_t)fine;
    } else {
        uint32_t coarse = env_word(env + 4);
        uint32_t fine = env_word(env + 8);
        ticks = UINT64_C(625) * coarse + fine;
    }

    uint32_t packed = (uint32_t)env_byte(env + 85) | (status << 8) |
                      (field22 << 16) | (field4 << 24);
    uint32_t field74 = env_halfword(env + 74);
    r_ble_log_internal_x4(0x40450003u, word, (uint32_t)(ticks >> 1),
                         field74, packed);

    uint32_t field0 = *emi_halfword(offset) & 31u;
    r_ble_log_internal_x1(0x4045015fu, (index << 16) | field0);
    r_sch_arb_remove(env, 1u);

    uint32_t flags_offset = offset + 24u;
    if ((*emi_halfword(flags_offset) & 0x0400u) != 0) {
        uint16_t flags = *emi_halfword(flags_offset);
        *emi_halfword(flags_offset) = (uint16_t)(flags & 0xfbffu);
        if (env_byte(env + 98) == 1u)
            r_lld_sync_trunc_ind(id);
        ((volatile unsigned char *)env)[99] = 0;
    }

    r_lld_sync_process_pkt_rx(id);

    uint8_t state = env_byte(env + 99);
    if ((state == 2u || (env_byte(env + 100) == 0 && state == 1u)) &&
        env_byte(env + 98) == 1u) {
        r_lld_sync_trunc_ind(id);
        ((volatile unsigned char *)env)[99] = 0;
    }

    if (env_byte(env + 91) == 2u)
        return r_lld_sync_cleanup(id, 0u);
    return r_lld_sync_sched(id, status);
}
