/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *g_config_data;
extern void *psni_info;
extern void *SC_EVENT;
extern void *SC_TAG;
extern void **g_osi_funcs_p;
extern uint32_t g_touch_timeout;
extern uint8_t SnifGlob[32];
extern uint8_t restart_ht20_timer[20];
extern uint8_t lock_type[8];
extern uint8_t br_addr[6];

extern uint32_t sc_os_get_time_ms(void);
extern uint32_t sc_is_sync_frame(uint32_t, uint32_t, const void *,
                                 const void *, uint32_t, uint32_t, uint32_t);
extern void sc_set_state(uint32_t, uint32_t, uint32_t);
extern void sc_smartconfig_restart(void *);
extern uint32_t sc_data_frame(uint32_t);
extern uint32_t sc_group_frame(uint32_t);
extern uint32_t sc_start_frame(uint32_t);
extern uint32_t sc_get_data_index(uint32_t);
extern uint32_t sc_get_group_index(uint32_t);
extern void sc_try_to_sync_pos(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t sc_get_data_score(uint32_t, uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);
extern void sc_pkg_save(void *, const void *, const void *, uint32_t, uint32_t);
extern uint32_t sc_pkg_cmp(void *, const void *, const void *, uint32_t, uint32_t);
extern uint32_t sc_try_to_replace_same_pos(uint32_t, uint32_t, uint32_t);
extern uint32_t sc_recv_completed(uint32_t);
extern uint32_t sc_get_ssid_passwd(uint32_t);

/* Keep these as external calls, including the fixed-length comparisons. */
extern int broadcast_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *broadcast_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*log_time_fn)(void);
typedef void (*timer_fn)(void *);
typedef void (*timer_set_fn)(void *, void (*)(void *), void *);
typedef void (*timer_arm_fn)(void *, uint32_t, uint32_t);
typedef int (*event_post_fn)(void *, int32_t, void *, size_t, uint32_t);

static const char log_type[] = "I (%d) %s: TYPE: ESPTOUCH_V2\n";
static const char log_offset[] = "I (%d) %s: offset:%d tods: %d\n";
static const char log_data[] = "I (%d) %s: %d/%d [%d] %3x %d %d\n";
static const char log_group[] = "I (%d) %s: %d/0 %3x %d %d\n";

static uint16_t rd16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static uint32_t rd32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static void wr16(uint8_t *p, uint16_t v)
{
    *(alias_u16 *)p = v;
}

static void wr32(uint8_t *p, uint32_t v)
{
    *(alias_u32 *)p = v;
}

static const void *rdptr(const uint8_t *p)
{
    return (const void *)(uintptr_t)rd32(p);
}

static uint8_t *slot_at(void *base, uint32_t slot)
{
    return (uint8_t *)base + 20u * slot;
}

static void on_sync(uint32_t slot, uint32_t mode)
{
    sc_set_state(3, slot, mode);

    uint8_t *sniffer = psni_info;
    if (sniffer[0] != 1) {
        sniffer[0] = 1;
        wr32(SnifGlob + 20, 3);
        SnifGlob[25] = 1;

        void **osi = g_osi_funcs_p;
        if (osi && osi[83]) {
            log_fn log = (log_fn)osi[83];
            const char *tag = SC_TAG;
            uint32_t time = ((log_time_fn)osi[85])();
            log(3, tag, log_type, (int)time, (const char *)SC_TAG);
        }

        ((timer_fn)g_osi_funcs_p[57])(restart_ht20_timer);
        ((timer_fn)g_osi_funcs_p[58])(restart_ht20_timer);
        ((timer_set_fn)g_osi_funcs_p[59])(restart_ht20_timer,
                                        sc_smartconfig_restart, NULL);
        uint32_t timeout = *(const uint8_t *)&g_touch_timeout;
        ((timer_arm_fn)g_osi_funcs_p[56])(restart_ht20_timer,
                                        1000u * timeout, 0);
        ((event_post_fn)g_osi_funcs_p[45])(SC_EVENT, 1, NULL, 0, UINT32_MAX);
        wr32(lock_type, 0);
    }

    void **osi = g_osi_funcs_p;
    if (osi && osi[83]) {
        log_fn log = (log_fn)osi[83];
        const char *tag = SC_TAG;
        uint32_t time = ((log_time_fn)osi[85])();
        int offset = slot_at(g_config_data, slot)[1];
        log(3, tag, log_offset, (int)time, (const char *)SC_TAG,
            offset, (int)slot);
    }
}

uint32_t sc_recv_callback_broadcast(uint32_t arg)
{
    const uint8_t *packet = (const uint8_t *)(uintptr_t)arg;
    uint32_t now = sc_os_get_time_ms();
    uint32_t slot = packet[20];
    const void *addr12 = rdptr(packet + 12);
    uint8_t *base = g_config_data;
    uint32_t mode = packet[21];
    const void *addr8 = rdptr(packet + 8);
    const void *addr16 = rdptr(packet + 16);
    uint16_t seq = rd16(packet + 4);
    uint8_t *entry = slot_at(base, slot);
    uint8_t state = entry[0];
    uint16_t length = rd16(packet + 2);
    uint8_t frame = packet[0];
    uint32_t result = 0;
    uint16_t last_index = 0;

    if (state == 0) {
        result = sc_is_sync_frame(frame, length, addr16, addr8, mode, slot, seq);
        if (result != 0) {
            on_sync(slot, mode);
            result = 3;
        }
        goto update_history;
    }
    if (state != 3)
        goto update_history;

    if (broadcast_memcmp(addr8, base + 0xa30, 6) != 0 ||
        broadcast_memcmp(addr12, br_addr, 6) != 0 ||
        broadcast_memcmp(addr16, base + 0xaee, 6) != 0)
        return 0;

    uint32_t previous_time = rd32(entry + 16);
    int long_gap = now - previous_time > 400u &&
                   base[0xa37] != 0 && previous_time < now;
    uint32_t seq_delta = ((uint32_t)seq - rd16(entry + 12)) & 0xfffu;
    if (seq_delta == 0) {
        wr32(entry + 16, now);
        return 0;
    }
    if (seq_delta > 999) {
        wr32(entry + 16, now);
        if (!long_gap)
            goto update_history;
    }

    uint8_t offset = entry[1];
    if (length <= offset)
        return 0;
    length = (uint16_t)(length - offset);

    if (!sc_data_frame(length)) {
        if (!sc_group_frame(length) && !sc_start_frame(length))
            return 0;

        uint32_t group = sc_get_group_index(length);
        entry = slot_at(g_config_data, slot);
        if (entry[8] != 0)
            sc_try_to_sync_pos(slot, rd16(entry + 12), (uint8_t)seq,
                               entry[2], group);
        entry = slot_at(g_config_data, slot);
        entry[3] = (uint8_t)group;
        entry[2] = (uint8_t)group;
        wr16(entry + 10, seq);
        entry[7] = 100;

        if (SnifGlob[24] == 1) {
            void **osi = g_osi_funcs_p;
            if (osi && osi[83]) {
                log_fn log = (log_fn)osi[83];
                const char *tag = SC_TAG;
                uint32_t time = ((log_time_fn)osi[85])();
                log(3, tag, log_group, (int)time, (const char *)SC_TAG,
                    (int)(uint8_t)(group >> 3), (unsigned)seq,
                    (int)length, (int)slot);
            }
        }
        result = 3;
        goto check_completion;
    }

    uint32_t data_index = sc_get_data_index(length);
    entry = slot_at(g_config_data, slot);
    uint32_t group_offset = entry[2];
    last_index = (uint16_t)data_index;
    if (last_index > 8)
        return 0;
    uint16_t position = (uint16_t)(last_index + group_offset);

    if (data_index < entry[5] ||
        (data_index == entry[5] && rd16(entry + 14) != length) ||
        long_gap) {
        if (entry[8] != 0)
            sc_try_to_sync_pos(slot, rd16(entry + 12), (uint8_t)seq,
                               group_offset, UINT32_MAX);
        slot_at(g_config_data, slot)[8] = 1;
    }

    uint8_t position_byte = (uint8_t)(data_index + group_offset);

process_data:
    base = g_config_data;
    entry = slot_at(base, slot);
    if (entry[8] != 0) {
        uint32_t record_offset = 4u * (data_index + 9u * slot + 634u);
        sc_pkg_save(base + record_offset, addr8, addr12, slot, length);
        base = g_config_data;
        entry = slot_at(base, slot);
        uint8_t count = entry[8];
        uint8_t delta = count == 1 ? 1 : (uint8_t)(seq - rd16(entry + 12));
        base[record_offset + 2u] = delta;
        entry[8] = (uint8_t)(count + 1u);
        result = 4;
        goto update_history;
    }

    uint32_t score = sc_get_data_score(rd16(entry + 10), seq,
                                       rd16(entry + 12), position_byte,
                                       entry[3], slot);
    if (score == 0) {
        result = 4;
        goto update_history;
    }
    if (score < entry[7])
        entry[7] = (uint8_t)score;
    wr16(entry + 10, seq);

    if (SnifGlob[24] == 1) {
        void **osi = g_osi_funcs_p;
        if (osi && osi[83]) {
            log_fn log = (log_fn)osi[83];
            const char *tag = SC_TAG;
            uint32_t time = ((log_time_fn)osi[85])();
            int group = slot_at(g_config_data, slot)[2] >> 3;
            log(3, tag, log_data, (int)time, (const char *)SC_TAG,
                group, (int)data_index, (int)score, (unsigned)seq,
                (int)length, (int)slot);
        }
    }

    if ((uint16_t)(position - 1u) > 310)
        return 0;
    slot_at(g_config_data, slot)[3] = position_byte;

    for (uint32_t bank = 0; bank < 2; ++bank) {
        uint32_t record_offset = 40u + 4u * (position + 312u * bank);
        uint32_t differs = sc_pkg_cmp((uint8_t *)g_config_data + record_offset,
                                      addr8, addr12, bank, length);
        base = g_config_data;
        uint8_t *stored_score = base + record_offset + 2u;
        uint32_t old_score = *stored_score;

        if (old_score < score) {
            *stored_score = (uint8_t)score;
            if (differs != 0) {
                slot_at(base, bank)[6] = 1;
                sc_pkg_save(base + record_offset, addr8, addr12, bank, length);
            }
        } else if (old_score == score) {
            if (differs == 0) {
                *stored_score = (uint8_t)(score + 1u);
            } else if (sc_try_to_replace_same_pos(bank, position, length) == 0) {
                stored_score = (uint8_t *)g_config_data + record_offset + 2u;
                *stored_score >>= 1;
            }
        } else if (packet[20] == bank) {
            entry = slot_at(base, bank);
            if (differs != 0) {
                if (entry[8] == 0) {
                    entry[8] = 1;
                    slot = bank;
                    goto process_data;
                }
            } else if (entry[7] > 49 && old_score - score <= 9) {
                entry[7] = (uint8_t)((entry[7] + old_score) >> 1);
            }
        }
    }
    slot = packet[20];
    result = 4;

check_completion:
    base = g_config_data;
    entry = slot_at(base, slot);
    uint8_t high_water = entry[4];
    /* Retail loads +4 before +3 (0x508/0x50c). After an app log hook stopped smartconfig the
       table pointer is NULL here, and the first of these loads is the one that faults. */
    __asm__ volatile ("" : : : "memory");
    uint8_t current = entry[3];
    if (high_water < current)
        high_water = current;
    entry[4] = high_water;

    uint32_t groups = base[0xa37];
    if (high_water >= 8u * groups && groups != 0 && entry[6] != 0 &&
        sc_recv_completed(slot) != 0) {
        base = g_config_data;
        slot_at(base, slot)[6] = 0;
        broadcast_memcpy(base + 0xaee, rdptr(packet + 16), 6);
        if (sc_get_ssid_passwd(slot) == 0) {
            sc_set_state(7, slot, mode);
            return 6;
        }
    }

update_history:
    entry = slot_at(g_config_data, slot);
    wr16(entry + 12, seq);
    wr32(entry + 16, now);
    entry[5] = (uint8_t)last_index;
    wr16(entry + 14, length);
    return result;
}
