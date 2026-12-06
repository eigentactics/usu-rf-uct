/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern uint8_t esp_mesh_quick_funcs[176];

extern int wifi_get_macaddr(uint32_t, uint8_t *);
extern uint8_t *ieee80211_getmgtframe(uint8_t **, uint32_t, uint32_t);
extern void ieee80211_send_setup(void *, void *, uint32_t, uint32_t,
                                 uint8_t *, uint8_t *, uint8_t *);
extern void ieee80211_set_tx_desc(void *, void *, uint32_t, uint32_t, uint32_t);
extern int chm_is_at_home_channel(void);
extern void ic_tx_pkt(void *);

/* Preserve the external memcpy call rather than expanding it as a builtin. */
extern void *mesh_awake_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t mesh_u16 __attribute__((__may_alias__));
typedef uint32_t mesh_u32 __attribute__((__may_alias__));

typedef uint8_t *(*mesh_awake_writer)(uint8_t *, uint8_t *,
                                      uint32_t, uint32_t, uint32_t);

static uint32_t mesh_load32(const void *p)
{
    return *(const volatile mesh_u32 *)p;
}

int ieee80211_public_action_send_mesh_awake(uint32_t arg0, uint32_t arg1,
                                            uint32_t arg2)
{
    static const uint8_t oui[3] = {0x18, 0xfe, 0x34};

    if (mesh_load32(esp_mesh_quick_funcs + 168) == 0)
        return -1;

    uint8_t *iface = (uint8_t *)(uintptr_t)mesh_load32(g_ic + 16);
    void *node = (void *)(uintptr_t)mesh_load32(iface + 228);
    if (node == NULL)
        return -1;

    _Alignas(4) uint8_t dst[6] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
    _Alignas(4) uint8_t src[6] = {0};
    (void)wifi_get_macaddr(0, src);

    uint8_t *body = NULL;
    uint8_t *frame = ieee80211_getmgtframe(&body, 24, 60);
    if (frame == NULL)
        return -1;

    *(volatile mesh_u16 *)(frame + 20) = 24;
    uint8_t *prefix = body;
    prefix[0] = 4;
    prefix[1] = 9;
    (void)mesh_awake_copy(prefix + 2, oui, sizeof oui);

    uint8_t *payload = body + 5;
    mesh_awake_writer writer =
        (mesh_awake_writer)(uintptr_t)mesh_load32(esp_mesh_quick_funcs + 168);
    body = payload;
    uint8_t *end = writer(payload, src, arg0, arg1, arg2);

    uint8_t *desc = (uint8_t *)(uintptr_t)mesh_load32(frame + 4);
    uint32_t header_len = *(const volatile mesh_u16 *)(frame + 20);
    body = end;
    uint32_t data_addr = mesh_load32(desc + 4);
    uint16_t body_len = (uint16_t)((uintptr_t)end - (data_addr + header_len));
    *(volatile mesh_u16 *)(frame + 22) = body_len;

    volatile mesh_u32 *flags = (volatile mesh_u32 *)desc;
    *flags |= UINT32_C(0x80000000);
    *flags |= UINT32_C(0x40000000);
    *flags &= UINT32_C(0xdfffffff);
    *flags = (*flags & UINT32_C(0xff000fff)) |
             (((header_len + body_len) & UINT32_C(0xfff)) << 12);

    /* Retail +0xc6/+0x108: a5 = a6 = sp+16, the broadcast dst, also passed as the BSSID. */
    ieee80211_send_setup(node, frame, 208, 16, src, dst, dst);
    ieee80211_set_tx_desc(node, frame, 7, 2, 0);
    if (chm_is_at_home_channel() != 0)
        ic_tx_pkt(frame);

    return 0;
}
