/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_icmp_send_pcb[];

extern void *pbuf_alloc(int layer, uint16_t length, int type);
extern uint16_t pbuf_free(void *pbuf);
extern void raw_bind_netif(void *pcb, const void *netif);
extern int8_t raw_sendto(void *pcb, void *pbuf, const void *destination);

/* Use a non-builtin identifier to retain the external memcpy call. */
extern void *copy_group_address(void *, const void *, size_t) __asm__("memcpy");

uint32_t send_mldv2_joinleave_netif(uint32_t netif, uint32_t group,
                                   uint32_t operation)
{
    void *pbuf = pbuf_alloc(54, 28, 640);
    if (pbuf == NULL)
        return UINT32_C(257);

    uint8_t *payload;
    __builtin_memcpy(&payload, (const uint8_t *)pbuf + 4, sizeof payload);

    payload[0] = 143;
    payload[1] = 0;
    payload[2] = 0;
    payload[3] = 0;
    payload[4] = 0;
    payload[5] = 0;
    payload[6] = 0;
    payload[7] = 1;
    payload[8] = (uint8_t)(operation + UINT32_C(3));
    payload[9] = 0;
    payload[10] = 0;
    payload[11] = 0;
    copy_group_address(payload + 12, (const void *)(uintptr_t)group, 16);

    uint8_t *pcb;
    __builtin_memcpy(&pcb, s_icmp_send_pcb, sizeof pcb);
    pcb[68] = 2;
    pcb[69] = 0;
    pcb[70] = 1;
    raw_bind_netif(pcb, (const void *)(uintptr_t)netif);

    __builtin_memcpy(&pcb, s_icmp_send_pcb, sizeof pcb);
    const uint32_t destination[6] = {
        UINT32_C(0x000002ff), 0, 0, UINT32_C(0x16000000), 0, 6
    };
    int8_t status = raw_sendto(pcb, pbuf, destination);

    (void)pbuf_free(pbuf);
    return status == 0 ? UINT32_C(0) : UINT32_MAX;
}
