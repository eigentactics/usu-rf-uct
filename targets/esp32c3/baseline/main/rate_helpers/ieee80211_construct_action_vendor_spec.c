/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "core/wifi_menuconfig.h"

extern uint8_t g_ic[];
extern const uint8_t *g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern const uint8_t ieee80211_ethbroadcast[6];
extern uint8_t s_random_seq_num_set;
extern uint16_t s_global_vendor_seq;

extern int chm_get_current_band(void);
extern int wifi_get_macaddr(uint32_t, uint8_t *);
extern void *get_iav_key(const uint8_t *);
extern uint8_t *cnx_node_search(const uint8_t *);
extern void *ieee80211_alloc_action_vendor_spec(void *, void *,
                                               const uint8_t *, uint32_t,
                                               uint8_t *);
extern uint32_t ic_get_default_sched(void);
extern uint8_t ic_get_espnow_rate(uint32_t);
extern void ieee80211_set_tx_pti(void *, uint32_t);
extern uint8_t ieee80211_espnow_get_init_flag(void);

/* Keep the explicit library calls even when builtins are enabled. */
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(p, off)  (*(volatile uint8_t *)((const uint8_t *)(p) + (off)))
#define U16(p, off) (*(volatile alias_u16 *)((const uint8_t *)(p) + (off)))
#define U32(p, off) (*(volatile alias_u32 *)((const uint8_t *)(p) + (off)))

static inline uint8_t *ptr_at(const void *base, size_t off)
{
    return (uint8_t *)(uintptr_t)U32(base, off);
}

static inline void call_lock_slot(size_t off)
{
    typedef void (*lock_fn)(void *);
    lock_fn fn = (lock_fn)(uintptr_t)U32(g_osi_funcs_p, off);
    fn(g_wifi_global_lock);
}

int ieee80211_construct_action_vendor_spec(uint32_t ifx,
                                          const uint8_t *destination,
                                          const uint8_t *payload,
                                          uint32_t payload_len,
                                          int tx_option,
                                          const uint32_t *rate_override,
                                          void **out)
{
    uint8_t source[6];
    uint8_t *vif, *node, *buf, *desc, *frame, *tx;
    uint32_t len, flags, config;
    uint16_t seq;
    int status = 0;
    int band = chm_get_current_band();

    (void)wifi_get_macaddr(ifx, source);
    uint8_t *key = get_iav_key(destination);
    call_lock_slot(84);

    if (ifx == 0) {
        vif = ptr_at(g_ic, 16);
        if (vif == NULL) {
            status = 0x3004;
            goto unlock;
        }
        node = ptr_at(vif, 228);
        if (node == NULL || call_memcmp(node + 4, destination, 6) != 0)
            node = ptr_at(vif, 232);
    } else if (ifx == 1) {
        vif = ptr_at(g_ic, 20);
        if (vif == NULL) {
            status = 0x3004;
            goto unlock;
        }
        node = cnx_node_search(destination);
        if (node == NULL)
            node = ptr_at(ptr_at(g_ic, 20), 236);
    } else {
        status = 0x3004;
        goto unlock;
    }

    buf = ieee80211_alloc_action_vendor_spec(vif, (void *)destination,
                                             payload, payload_len, key);
    if (buf == NULL) {
        status = 0x101;
        goto unlock;
    }

    desc = ptr_at(buf, 4);
    len = U16(buf, 20);
    len += U16(buf, 22);
    U32(buf, 36) = 0;

    U32(desc, 0) |= 0x80000000u;
    flags = U32(desc, 0);
    frame = ptr_at(desc, 4);
    U32(desc, 0) = flags | 0x40000000u;
    U32(desc, 0) &= 0xdfffffffu;
    U32(desc, 0) = (U32(desc, 0) & 0xff000fffu) |
                   ((len & 0xfffu) << 12);

    tx = ptr_at(buf, 44);
    flags = U32(tx, 0);
    U32(tx, 0) = flags & ~0x2000u;
    if (flags & 0x40000u)
        frame += 8;

    U16(frame, 0) = 0x00d0;
    U16(frame, 2) = 0;
    call_memcpy(frame + 4, destination, 6);
    call_memcpy(frame + 10, source, 6);
    call_memcpy(frame + 16, ieee80211_ethbroadcast, 6);

    if (key != NULL) {
        uint8_t *key_data;
        uint8_t key_id;
        uint8_t *ap_vif;

        U8(frame, 1) = 0x40;
        tx = ptr_at(buf, 44);
        ap_vif = ptr_at(g_ic, 20);
        U32(tx, 0) |= 1u;

        key_id = U8(key, 0);
        if (ap_vif == vif)
            key_id |= 0x40;
        U8(tx, 16) = key_id;

        key_data = ptr_at(key, 160);
        config = U32(key_data, 0) & 0xfu;
        U32(tx, 16) = (U32(tx, 16) & 0xfffff0ffu) | (config << 8);
    }

    config = U8(destination, 0);
    tx = ptr_at(buf, 44);
    if (config & 1u)
        U32(tx, 0) |= 0x402u;

    U32(tx, 0) |= 0x4010u;
    U8(tx, 4) = 7;
    U32(tx, 24) = *(volatile uint32_t *)(uintptr_t)0x60035000u;
    U32(tx, 16) = (U32(tx, 16) & ~0x80000u) | ((ifx & 1u) << 19);
    if (tx_option != 0)
        U32(tx, 20) = 128;

    U32(tx, 28) = ic_get_default_sched();
    uint8_t rate = ic_get_espnow_rate(ifx);
    tx = ptr_at(buf, 44);
    U8(tx, 12) = rate;

    size_t mode_off = (ifx == 1 ? 666u : 670u) + (band != 1);
    int mode_is_two = U8(g_ic, mode_off) == 2;
    flags = (U32(tx, 16) & ~0x40000u) | ((uint32_t)mode_is_two << 18);
    U32(tx, 16) = flags;

    if (ifx == 0) {
        if (U8(vif, 340) == 4)
            flags |= 0x10000u;
        else
            flags &= ~0x10000u;
        U32(tx, 16) = flags;
    }

    if (rate_override != NULL) {
        U8(tx, 12) = (uint8_t)U32(rate_override, 4);
        if (mode_is_two) {
            config = U32(rate_override, 0);
            flags = U32(tx, 16);
            if (config == 5)
                flags |= 0x40000u;
            else
                flags &= ~0x40000u;
            U32(tx, 16) = flags;
        }
    }

    ieee80211_set_tx_pti(buf, 8);
    if (g_wifi_menuconfig.privacy_enhancements != 0 &&
        U32(g_ic, 116) == 0 &&
        U32(vif, 312) == 0 &&
        ieee80211_espnow_get_init_flag() == 0 &&
        s_random_seq_num_set == 0) {
        typedef uint32_t (*random_fn)(void);
        random_fn random = (random_fn)(uintptr_t)U32(g_osi_funcs_p, 188);
        s_global_vendor_seq = (uint16_t)random();
        s_random_seq_num_set = 1;
    }

    if (node != NULL) {
        seq = U16(node, 206);
        U16(node, 206) = (uint16_t)(seq + 1u);
    } else {
        seq = s_global_vendor_seq;
        s_global_vendor_seq = (uint16_t)(seq + 1u);
    }

    U16(frame, 22) = (uint16_t)((uint32_t)seq << 4);
    *out = buf;

unlock:
    call_lock_slot(88);
    return status;
}
