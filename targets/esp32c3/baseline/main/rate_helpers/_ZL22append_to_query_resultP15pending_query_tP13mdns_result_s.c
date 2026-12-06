/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

extern size_t strnlen(const char *, size_t);
extern uint32_t _ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s(uint32_t);
extern uint32_t _ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s(uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint32_t load32(uint32_t base, uint32_t offset)
{
    return *(const alias_u32 *)(uintptr_t)(base + offset);
}

static uint16_t load16(uint32_t base, uint32_t offset)
{
    return *(const alias_u16 *)(uintptr_t)(base + offset);
}

static void store32(uint32_t base, uint32_t offset, uint32_t value)
{
    *(alias_u32 *)(uintptr_t)(base + offset) = value;
}

static void store16(uint32_t base, uint32_t offset, uint16_t value)
{
    *(alias_u16 *)(uintptr_t)(base + offset) = value;
}

static void store8(uint32_t base, uint32_t offset, uint8_t value)
{
    *(unsigned char *)(uintptr_t)(base + offset) = value;
}

uint32_t _ZL22append_to_query_resultP15pending_query_tP13mdns_result_s(
    uint32_t query, uint32_t result)
{
    /* Retail .rodata...str1.4: .LC4 ".default.service.arpa.", .LC5 "%s%s",
       .LC6 "%s.%s.%s%s". */
    static const char domain[] = ".default.service.arpa.";
    uint32_t ret = query;
    uint32_t host = load32(result, 28);

    if (host != 0) {
        uint32_t host_buffer = query + 256;
        (void)snprintf((char *)(uintptr_t)host_buffer, 256, "%s%s",
                       (const char *)(uintptr_t)host, domain);

        uint32_t type = load32(query, 1000);
        uint32_t addresses = load32(result, 48);
        if (type == 2) {
            ret = _ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s(addresses);
            store8(query, 960, (uint8_t)ret);
            store32(query, 968, load32(result, 8));
            if (ret != 0) {
                ret = _ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s(
                    load32(result, 48));
                store32(query, 964, ret);
            }
        } else {
            store32(query, 964, host_buffer);
            ret = _ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s(addresses);
            store8(query, 968, (uint8_t)ret);
            if (ret != 0) {
                ret = _ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s(
                    load32(result, 48));
                store32(query, 972, ret);
            }
        }
    }

    if (load32(result, 36) != 0) {
        uint32_t txt_buffer = query + 512;
        uint32_t out = txt_buffer;
        uint16_t used = 0;

        for (uint32_t i = 0; i < load32(result, 44); ++i) {
            uint32_t item = load32(result, 36) + 8u * i;
            size_t key_len = strnlen(
                (const char *)(uintptr_t)load32(item, 0), 64);
            ret = (uint32_t)key_len;

            uint32_t value = load32(item, 4);
            size_t value_len = 0;
            uint8_t len = (uint8_t)key_len;
            if (value != 0) {
                value_len = strnlen((const char *)(uintptr_t)value, 64);
                ret = (uint32_t)value_len;
                if (value_len != 0)
                    len = (uint8_t)(len + 1u + value_len);
            }

            if ((unsigned)used + len > 256u)
                break;

            store8(out++, 0, len);
            used = (uint16_t)(used + 1u + len);
            ret = (uint32_t)(uintptr_t)memcpy(
                (void *)(uintptr_t)out,
                (const void *)(uintptr_t)load32(item, 0), key_len);
            out += (uint32_t)key_len;

            if (value_len != 0) {
                store8(out++, 0, '=');
                ret = (uint32_t)(uintptr_t)memcpy(
                    (void *)(uintptr_t)out,
                    (const void *)(uintptr_t)load32(item, 4), value_len);
                out += (uint32_t)value_len;
            }
        }

        store16(query, 982, used);
        store32(query, 984, txt_buffer);
    }

    uint32_t proto = load32(result, 24);
    if (proto != 0) {
        uint32_t service = load32(result, 20);
        uint32_t instance = load32(result, 16);
        ret = (uint32_t)snprintf(
            (char *)(uintptr_t)query, 256, "%s.%s.%s%s",
            (const char *)(uintptr_t)instance,
            (const char *)(uintptr_t)service,
            (const char *)(uintptr_t)proto, domain);
        store32(query, 960, query);
        store16(query, 976, load16(result, 32));
        store32(query, 988, load32(result, 8));
    }

    return ret;
}
