/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_netif[];
extern uint8_t s_netif_prefix[];
extern uint8_t s_raw_pcb[];
extern uint8_t s_ra_moment_last[];
extern uint8_t s_netif_ra_enabled[];
extern uint8_t s_ra_txCount[];

extern int esp_openthread_task_switching_lock_acquire(uint32_t);
extern void esp_openthread_task_switching_lock_release(void);
extern void *esp_openthread_get_instance(void);
extern uint32_t otThreadGetDeviceRole(void *);
extern int otBorderRoutingGetOnLinkPrefix(void *, void *);
extern int otBorderRoutingGetOmrPrefix(void *, void *);

extern void *nd6_create_ra_with_hdr(uint16_t);
extern void nd6_append_option_pio(void *, const void *, uint8_t,
                                  uint32_t, uint32_t);
extern void append_rio_to_ra(void *, const void *, uint32_t);
extern void nd6_append_option_sll(void *, const uint8_t *);
extern void *esp_netif_get_handle_from_netif_impl(void *);
extern int esp_netif_get_mac(void *, uint8_t *);
extern int ip6addr_aton(const char *, void *);
extern int icmp6_raw_send(void *, const void *, void *, uint32_t);
extern uint8_t pbuf_free(void *);

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);
extern int64_t esp_timer_get_time(void);
extern uint32_t generate_random_time(uint32_t, uint32_t);

/* Match the RV32 tail call, which forwards the callee's a0 unchanged. */
extern uint32_t ra_sys_timeout(uint32_t, uint32_t (*)(uint32_t), uint32_t)
    __asm__("sys_timeout");

/* Keep the external copies present even when compiling with builtins. */
extern void *ra_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t second_netif_ra_send(uint32_t reason)
{
    _Alignas(4) uint8_t address[20];
    _Alignas(4) uint8_t address_work[20];
    _Alignas(4) uint8_t on_link[20];
    _Alignas(4) uint8_t omr_or_mac[20];
    _Alignas(4) uint8_t rio[17];

    esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    void *instance = esp_openthread_get_instance();
    uint32_t role = otThreadGetDeviceRole(instance);
    esp_openthread_task_switching_lock_release();

    void *packet = nd6_create_ra_with_hdr(104);
    if (packet == NULL) {
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to create header for br second netif ra\n", esp_log_timestamp(), "OPENTHREAD", "br_second_netif_create_ra", 74);
        goto build_failed;
    }

    ra_memcpy(address_work, s_netif_prefix, 16);
    /* The PIO uses the address bytes, not the trailing zone or padding. */
    ra_memcpy(address, address_work, 20);
    nd6_append_option_pio(packet, address, s_netif_prefix[16], 1800, 1800);

    uint32_t active = role >= 2;
    if (reason == 3 || active) {
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);
        int on_link_error = otBorderRoutingGetOnLinkPrefix(instance, on_link);
        int omr_error = otBorderRoutingGetOmrPrefix(instance, omr_or_mac);
        esp_openthread_task_switching_lock_release();

        if (on_link_error == 0) {
            ra_memcpy(rio, on_link, 17);
            append_rio_to_ra(packet, rio, active);
        }
        if (omr_error == 0) {
            ra_memcpy(rio, omr_or_mac, 17);
            append_rio_to_ra(packet, rio, active);
        }
    }

    void *netif = (void *)(uintptr_t)*(const alias_u32 *)(const void *)s_netif;
    void *handle = esp_netif_get_handle_from_netif_impl(netif);
    for (size_t i = 0; i < 6; ++i)
        omr_or_mac[i] = 0;

    if (esp_netif_get_mac(handle, omr_or_mac) != 0) {
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to get mac addr of the second netif\n", esp_log_timestamp(), "OPENTHREAD", "br_second_netif_create_ra", 107);
        pbuf_free(packet);
        goto build_failed;
    }

    nd6_append_option_sll(packet, omr_or_mac);
    ip6addr_aton("FF02::1", address_work);
    ra_memcpy(address, address_work, 20);

    void *pcb = (void *)(uintptr_t)*(const alias_u32 *)(const void *)s_raw_pcb;
    if (icmp6_raw_send(pcb, address, packet, 1) != 0)
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to send RA on the second netif\n", esp_log_timestamp(), "OPENTHREAD");
    pbuf_free(packet);
    goto update_timer;

build_failed:
    esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to create RA for the second netif\n", esp_log_timestamp(), "OPENTHREAD", "create_and_send_second_netif_ra", 126);

update_timer:;
    uint64_t now = (uint64_t)esp_timer_get_time();
    volatile alias_u32 *last =
        (volatile alias_u32 *)(void *)s_ra_moment_last;
    last[0] = (uint32_t)now;
    last[1] = (uint32_t)(now >> 32);

    if (s_netif_ra_enabled[0] == 0)
        return (uint32_t)now;

    uint8_t count = s_ra_txCount[0];
    if (count <= 3) {
        s_ra_txCount[0] = (uint8_t)(count + 1);
        uint32_t delay = generate_random_time(10000, 2000);
        return ra_sys_timeout(delay, second_netif_ra_send, 1);
    }

    uint32_t delay = generate_random_time(180000, 5000);
    return ra_sys_timeout(delay, second_netif_ra_send, 2);
}
