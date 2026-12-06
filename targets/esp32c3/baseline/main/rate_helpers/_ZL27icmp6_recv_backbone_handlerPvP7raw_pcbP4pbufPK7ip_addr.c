/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdlib.h>

extern uint8_t _ZL7s_netif[];

extern uint32_t icmp6_raw_recv_handler(uint32_t, uint32_t, uint32_t,
                                       uint32_t, uint32_t);
extern uint16_t pbuf_copy_partial(const void *, void *, uint16_t, uint16_t);
extern void _ZL25handle_netif_receive_taskPv(void *);
extern int32_t esp_openthread_task_queue_post(void (*)(void *), void *);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);
extern void *copy_source_address(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

/* The raw callback passes a fourth argument in a3. Capture it before
 * optimized code can reuse a3, while retaining the requested prototype. */
__attribute__((__noipa__, __optimize__("O0")))
uint32_t _ZL27icmp6_recv_backbone_handlerPvP7raw_pcbP4pbufPK7ip_addr(
    uint32_t arg, uint32_t pcb, uint32_t pbuf)
{
    uint32_t source_addr;
    __asm__ volatile ("mv %0, a3" : "=r"(source_addr) : : "memory");

    const uint8_t *p = (const uint8_t *)(uintptr_t)pbuf;
    if (*(const alias_u16 *)(p + 8) <= 40)
        return 0;

    uint32_t netif = *(const alias_u32 *)_ZL7s_netif;
    uint32_t payload = *(const alias_u32 *)(p + 4);
    if (icmp6_raw_recv_handler(arg, pcb, pbuf, source_addr, netif) != 0)
        return 0;

    uint16_t length = (uint16_t)(*(const alias_u16 *)(p + 8) - 40);
    void *data = malloc(length);
    if (data == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to allocate a buffer for payload\n", timestamp, "OPENTHREAD");
        return 0;
    }

    (void)pbuf_copy_partial(p, data, length, 40);

    uint8_t *task = malloc(28);
    if (task == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to allocate a buffer for netif reception\n", timestamp, "OPENTHREAD");
        free(data);
        return 0;
    }

    *(alias_u16 *)(task + 24) = length;
    *(alias_u32 *)(task + 20) = (uint32_t)(uintptr_t)data;
    (void)copy_source_address(task, (const void *)(uintptr_t)(payload + 8u), 20);

    if (esp_openthread_task_queue_post(_ZL25handle_netif_receive_taskPv, task) != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(2, "OPENTHREAD", "W (%lu) %s: Failed to send task to ot queue\n", timestamp, "OPENTHREAD");
        free(data);
        free(task);
    }

    return 0;
}
