/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern uint8_t *g_wifi_nvs;
extern const uint8_t *g_osi_funcs_p;
extern uint8_t esp_mesh_quick_funcs[];
extern uint32_t g_mesh_init_ps_type;
extern uint8_t g_beacon_idx;
extern void *g_beacon_eb[2];
extern uint8_t tim_offset;
extern uint8_t g_beacon_dtim_send_mc;
extern uint8_t beacon_send_start_flag;
extern uint32_t BcnIntvl;
extern uint8_t beacon_timer[20];

extern int ic_interface_enabled(uint32_t);
extern int ieee80211_sta_is_connected(void);
extern uint8_t esp_mesh_get_running_active_duty_cycle(void);
extern void wifi_mesh_event_post(uint32_t, void *, uint32_t);
extern void *ieee80211_beacon_alloc(void *, void *);
extern uint8_t *chm_get_home_channel(void);
extern int64_t hal_get_tsf_time(uint32_t);
extern uint32_t chm_get_band_from_chan(uint8_t);
extern int chm_is_at_home_channel(void);
extern void wifi_gpio_debug(uint32_t, uint32_t);
extern int ic_tx_pkt(void *);
extern uint32_t ic_get_next_tbtt(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int64_t __divdi3(int64_t, int64_t);
extern int64_t __moddi3(int64_t, int64_t);

/* Use a non-builtin C name so the three-byte copy remains an external call. */
extern void *beacon_memcpy(void *, const void *, size_t) __asm__("memcpy");

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4,
               "This translation unit requires the pinned ILP32 ABI");

typedef uint16_t beacon_u16 __attribute__((__may_alias__));
typedef uint32_t beacon_u32 __attribute__((__may_alias__));

static inline uint16_t read16(const void *p)
{
    return *(const beacon_u16 *)p;
}

static inline uint32_t read32(const void *p)
{
    return *(const beacon_u32 *)p;
}

static inline void write16(void *p, uint16_t value)
{
    *(beacon_u16 *)p = value;
}

static inline void write32(void *p, uint32_t value)
{
    *(beacon_u32 *)p = value;
}

static inline uint8_t *read_ptr(const void *p)
{
    return (uint8_t *)(uintptr_t)read32(p);
}

static inline uint8_t *beacon_desc(const void *eb)
{
    return read_ptr((const uint8_t *)eb + 44);
}

/*
 * The listing gives the relocations but not the bytes of the five retail
 * log strings. The descriptive literals below stand in for those strings;
 * the log call sites and numeric arguments are preserved.
 */
void ieee80211_hostap_send_beacon_process(void)
{
    _Alignas(4) uint8_t scratch[56];
    int enabled = ic_interface_enabled(1);
    int rebuilt = 0;

    if (enabled == 0) {
        wifi_log(1, 0x20000, 2, "softap interface disabled. stop beacon tx");
        return;
    }

    if (read32(g_ic + 116) != 0) {
        if (g_mesh_init_ps_type == 0) {
            /* The instruction at 0x78 selects the slot at +16, not +40. */
            uint32_t (*mesh_query)(void) =
                (uint32_t (*)(void))(uintptr_t)read32(esp_mesh_quick_funcs + 16);
            if (mesh_query() == 1)
                return;
        } else if (ieee80211_sta_is_connected() != 0) {
            write32(scratch, 0x00000100);
            write16(scratch + 4, 0);
            scratch[2] = esp_mesh_get_running_active_duty_cycle();
            write16(scratch + 4, read16(g_wifi_nvs + 1016));
            wifi_mesh_event_post(65, scratch, 6);
        }
    }

    if (g_ic[532] == 1 || (g_ic[487] == 1 && g_ic[488] != 0)) {
        uint8_t *ap = read_ptr(g_ic + 20);
        if (ap == NULL)
            return;

        unsigned slot = (g_beacon_idx + 1u) & 1u;
        void *bss = read_ptr(ap + 236);
        g_beacon_idx = (uint8_t)slot;
        g_ic[532] = 0;

        void *allocated = ieee80211_beacon_alloc(bss, scratch);
        unsigned current = g_beacon_idx;
        g_beacon_eb[slot] = allocated;
        uint8_t *eb = g_beacon_eb[current];
        if (eb == NULL) {
            wifi_log(1, 0x20040, 2, "bcn a f\n");
            goto rearm;
        }

        uint32_t data_addr = read32(read_ptr(eb + 4) + 4);
        uint32_t header_size =
            (read32(beacon_desc(eb)) & 0x00040000u) ? 32u : 24u;
        tim_offset = (uint8_t)(read32(scratch + 12) - data_addr - header_size);
        rebuilt = enabled;
    }

    uint8_t *eb = g_beacon_eb[g_beacon_idx];
    if (eb == NULL) {
        wifi_log(1, 0x20040, 2, "bcn a f\n");
        goto rearm;
    }

    uint32_t flags = read32(beacon_desc(eb));
    if ((flags & 0x00800000u) != 0) {
        wifi_log(1, 0x20040, 2, "The previous beacon was not Tx done");
        goto rearm;
    }

    uint8_t *frame = read_ptr(read_ptr(eb + 4) + 4);
    uint8_t *bss = read_ptr(read_ptr(g_ic + 20) + 236);
    if ((flags & 0x00040000u) != 0)
        frame += 8;

    uint8_t *home = chm_get_home_channel();
    unsigned offset = tim_offset;
    uint8_t *body = frame + 24;
    uint8_t *tim = body + offset;

    write16(frame + 22, (uint16_t)((uint32_t)read16(bss + 206) << 4));
    if (read32(g_ic + 116) == 0 || rebuilt == 0)
        write16(bss + 206, (uint16_t)(read16(bss + 206) + 1u));

    if (g_ic[536] == 1)
        g_ic[538] = (uint8_t)((~g_ic[538]) & 1);

    int64_t tsf = hal_get_tsf_time(1);
    const uint8_t *nvs = g_wifi_nvs;
    uint32_t interval = read16(nvs + 1016);
    uint32_t period = nvs[1339];
    int64_t quotient = __divdi3(tsf, (interval / 100u) * 102400u);
    int64_t remainder = __moddi3(quotient, period);
    uint8_t dtim_count = (uint8_t)(period - 1u - (uint32_t)remainder);

    tim[2] = dtim_count;
    uint8_t bitmap_control = g_ic[430];
    tim[4] = bitmap_control;
    beacon_memcpy(tim + 5, g_ic + 431, 3);

    uint8_t send_mc = bitmap_control & 1u;
    if (dtim_count != 0) {
        tim[4] = (uint8_t)(bitmap_control & 0xfeu);
        send_mc = 0;
    }

    uint8_t channel = home[0];
    g_beacon_dtim_send_mc = send_mc;
    uint32_t band = chm_get_band_from_chan(channel);
    if (band - 1u <= 1u && offset >= 3u) {
        uint8_t *ds = body + (offset - 3u);
        if (ds[0] == 3 && ds[1] == 1)
            ds[2] = home[0];
    }

    uint32_t stamp = *(volatile uint32_t *)(uintptr_t)0x60035000u;
    write32(beacon_desc(g_beacon_eb[g_beacon_idx]) + 24, stamp);
    write32(frame + 24, stamp);
    write32(frame + 28, 0);

    if (chm_is_at_home_channel() == 0)
        goto rearm;

    beacon_send_start_flag |= 1u;
    uint8_t *desc = beacon_desc(g_beacon_eb[g_beacon_idx]);
    write32(desc, read32(desc) | 0x00800000u);
    wifi_gpio_debug(13, 2);

    if (ic_tx_pkt(g_beacon_eb[g_beacon_idx]) == 1) {
        desc = beacon_desc(g_beacon_eb[g_beacon_idx]);
        write32(desc, read32(desc) & ~0x00800000u);
        wifi_log(1, 1024, 2, "(error)ic_tx_pkt beacon, failed");
        goto rearm;
    }

    if (g_ic[487] == 1) {
        uint8_t remaining = g_ic[488];
        if (remaining != 0) {
            g_ic[488] = --remaining;
            if (remaining == 0)
                g_ic[532] = 1;
        }
    }
    return;

rearm:
    ;
    void (*disarm)(void *) =
        (void (*)(void *))(uintptr_t)read32(g_osi_funcs_p + 228);
    disarm(beacon_timer);

    uint32_t next = ic_get_next_tbtt();
    BcnIntvl = next;

    void (*arm)(void *, uint32_t, int) =
        (void (*)(void *, uint32_t, int))(uintptr_t)read32(g_osi_funcs_p + 224);
    arm(beacon_timer, next, 0);
}
