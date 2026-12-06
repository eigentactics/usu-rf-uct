/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;

#define MEM8(addr)  (*(volatile uint8_t *)(uintptr_t)(addr))
#define MEM16(addr) (*(volatile alias_u16 *)(uintptr_t)(addr))
#define MEM32(addr) (*(volatile alias_u32 *)(uintptr_t)(addr))

#define IP(offset, type)  ((type)r_ip_funcs_p[(offset) / 4u])
#define PLF(offset, type) ((type)r_plf_funcs_p[(offset) / 4u])

typedef uintptr_t (*map_fn)(uint32_t);
typedef uintptr_t (*get_ptr_fn)(void);
typedef uint32_t (*query_fn)(uint32_t);
typedef void (*action_fn)(void);
typedef void (*index_fn)(uint32_t);
typedef void (*scan_fn)(void *);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*process_fn)(uint32_t, uint32_t, uint32_t, void *);

struct rx_scratch {
    uint32_t word0;
    uint32_t word1;
    uint16_t flags;
    uint8_t untouched[2];
};

__attribute__((section(".iram1.5")))
uint32_t r_lld_scan_process_pkt_rx_hack(uint32_t index)
{
    uintptr_t env = MEM32(lld_scan_env);
    const uintptr_t scan = MEM32(env + 4u * index);
    const uint32_t control_offset = 14u * (uint8_t)(9u * MEM8(env + 13u));

    for (;;) {
        const uint32_t pending = IP(676, query_fn)(MEM8(scan + 56u));

        if (pending == 0) {
            uintptr_t base = PLF(188, map_fn)(0x1400u);
            if ((MEM16(base + control_offset) & 0x8000u) != 0) {
                base = PLF(188, map_fn)(0x1400u);
                const uint16_t saved = MEM16(base + control_offset);
                base = PLF(188, map_fn)(0x1400u);
                MEM16(base + control_offset) = saved & 0x7fffu;
            }
            return (uint32_t)base;
        }

        const uint32_t descriptor = MEM8((uintptr_t)p_lld_env + 216u);
        const uint32_t descriptor_offset = 20u * descriptor;

        uintptr_t base = PLF(188, map_fn)(0x1000u);
        (void)MEM16(base + descriptor_offset + 18u);

        base = PLF(188, map_fn)(0x1000u);
        const uint16_t status = MEM16(base + descriptor_offset + 2u);

        if (MEM16(scan + 54u) <= 1650u) {
            const uint32_t header_offset = descriptor_offset + 4u;
            base = PLF(188, map_fn)(0x1000u);
            const uint32_t pdu = MEM16(base + header_offset) & 0xfu;
            uint32_t eligible;

            if (pdu <= 6u) {
                env = MEM32(lld_scan_env);
                eligible = MEM8(env + 23u);
                if (eligible != 0)
                    IP(2352, scan_fn)((void *)scan);
                else
                    eligible = pending;
            } else {
                base = PLF(188, map_fn)(0x1000u);
                const uint16_t ext = MEM16(base + descriptor_offset + 16u);
                base = PLF(188, map_fn)(0x1000u);
                const uint16_t header = MEM16(base + header_offset);
                eligible = (ext & 0x3fu) < (uint32_t)(header >> 8);
            }

            const uint32_t masked_pdu = (296u >> pdu) & 1u;
            uint32_t blocked = pdu > 8u ? pending : masked_pdu;
            const uintptr_t config = PLF(240, get_ptr_fn)();
            if (MEM8(config + 24u) == 0 && pdu > 6u)
                blocked = pending;

            if ((status & 0x602du) == 0 && eligible != 0 && blocked == 0) {
                struct rx_scratch scratch;
                scratch.flags = 0x00ffu;
                MEM8(scan + 67u) = 1;
                scratch.word0 = 0;
                scratch.word1 = 0;

                if (pdu > 8u || masked_pdu != 0) {
                    /* The diagnostic string at .LC0 was not supplied. */
                    PLF(8, assert_fn)(0, "lld_scan.c", 668);
                }

                if (pdu <= 6u)
                    IP(1056, process_fn)(index, pdu, descriptor, &scratch);
                else
                    IP(1036, process_fn)(index, pdu, descriptor, &scratch);

                IP(1060, process_fn)(index, pdu, descriptor, &scratch);
            } else if ((MEM32(0x60031048u) & 8u) != 0) {
                IP(1064, index_fn)(index);
                env = MEM32(lld_scan_env);
                if (MEM8(env + 23u) != 0)
                    IP(2352, scan_fn)((void *)scan);
            }
        }

        IP(680, action_fn)();
    }
}
