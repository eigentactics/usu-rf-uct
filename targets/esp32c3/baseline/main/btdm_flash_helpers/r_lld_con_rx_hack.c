/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * RV32 ILP32 ABI declarations. The time result occupies a0 and a1,
 * in that order.
 */
typedef struct {
    uint32_t coarse;
    uint32_t fine;
} rwip_time_result;

extern rwip_time_result r_rwip_time_get(void);
extern uint32_t r_lld_rxdesc_check_hack(uint32_t link_id);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_assert_err(const char *condition, const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t arg);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t arg1, uint32_t arg2);
extern void r_lld_con_rx_sync_time_update(uint32_t link_id, void *env);
extern uint32_t r_lld_con_rx_llcp_check(uint32_t link_id, void *env,
                                      uint32_t llid, uint32_t length);

/* The original passes the a0 left by channel assessment directly to free. */
extern uintptr_t r_lld_con_rx_channel_assess_hack(void *env, uint32_t result);
extern void r_lld_rxdesc_free(uintptr_t a0);

extern void *volatile lld_con_env[];
extern void *volatile p_lld_env;
extern unsigned char sdk_cfg_priv_opts[];

/*
 * Bind these to the original lld_con.o storage. If the labels are local
 * in the archive member, export aliases for them when integrating this
 * replacement. In particular, the per-link cache must not be duplicated.
 */
extern unsigned char rx_cache[] __asm__("w59_lld_con_LANCHOR2");
extern const char rx_assert_file[] __asm__("w59_lld_con_LC0");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define M8(addr)  (*(volatile unsigned char *)(uintptr_t)(addr))
#define M16(addr) (*(volatile alias_u16 *)(uintptr_t)(addr))
#define M32(addr) (*(volatile alias_u32 *)(uintptr_t)(addr))

static inline uint16_t rx_desc_halfword(uint32_t offset)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(0x1000u);
    return M16(base + offset);
}

static inline void rx_cache_store(uintptr_t cache, uint16_t status,
                                  uint16_t header)
{
    M8(cache + 2u) = (uint8_t)status;
    M16(cache) = header;
}

__attribute__((section(".iram1.4")))
uint32_t r_lld_con_rx_hack(uint32_t link_id)
{
    rwip_time_result now = r_rwip_time_get();
    void *env = lld_con_env[link_id];
    uintptr_t e = (uintptr_t)env;

    M16(e + 132u) = (uint16_t)(M16(e + 132u) & 0xfffbu);

    uintptr_t cache = (uintptr_t)rx_cache + (link_id << 2);
    uint32_t cs_offset = 90u * link_id + 80u;

    for (;;) {
        uint32_t result = r_lld_rxdesc_check_hack(link_id);
        if (result == 0u)
            return 0u;

        uint32_t index = M8((uintptr_t)p_lld_env + 216u);
        uint32_t desc = 20u * index;
        uint16_t status = rx_desc_halfword(desc + 2u);
        uint16_t header = rx_desc_halfword(desc + 4u);
        uint32_t kind = rx_desc_halfword(desc + 6u) >> 14;
        uint32_t length = header >> 8;

        if (kind >= 2u) {
            if ((status & 0x2fu) == 0u && length == 0u) {
                uint32_t stamp_hi = rx_desc_halfword(desc + 10u);
                if ((stamp_hi & 0xf000u) != 0u)
                    r_assert_err(0, rx_assert_file, 1000u);

                uint32_t stamp_lo = rx_desc_halfword(desc + 8u);
                uint32_t stamp = (stamp_hi << 16) | stamp_lo;
                uint32_t stamp_fine = rx_desc_halfword(desc + 12u) & 1023u;
                uint32_t ticks = (now.coarse - stamp) & 0x0fffffffu;
                uint32_t coarse_delta;

                if (ticks <= 0x08000000u) {
                    coarse_delta = 625u * ticks;
                } else {
                    uint32_t reverse = (stamp - now.coarse) & 0x0fffffffu;
                    coarse_delta = 0u - 625u * reverse;
                }

                uint32_t delta = now.fine - (624u - stamp_fine) + coarse_delta;
                delta += 2u * M16((uintptr_t)sdk_cfg_priv_opts + 62u);
                uint16_t flags = M16(e + 132u);
                uint32_t limit = kind == 2u ? 767u : 251u;

                /* Signed RV32 comparison, expressed with unsigned arithmetic. */
                int accept = (delta & 0x80000000u) != 0u || delta <= limit;
                if (!accept && (M8(cache + 2u) & 0x2eu) == 0u) {
                    uint16_t previous = M16(cache);
                    accept = ((previous ^ header) & 0xffu) == 0u
                             && (previous >> 8) != 0u;
                }

                if (accept) {
                    M16(e + 132u) = (uint16_t)(flags | 0x8000u);
                    rx_cache_store(cache, status, header);
                }
            }

            uint16_t flags = M16(e + 132u);
            if ((flags & 0x8000u) == 0u)
                M16(e + 132u) = (uint16_t)(flags & 0xf7ffu);

            if ((status & 1u) == 0u &&
                (M16(e + 132u) & 0x8000u) == 0u) {
                rx_cache_store(cache, status, header);
                r_ble_log_internal_x2(0x20c3010cu,
                                      ((uint32_t)header << 16) | header,
                                      (kind << 8) | link_id);
            }
        }

        r_ble_log_internal_x2(0x20c3010du,
                              ((uint32_t)header << 16) | status,
                              (index << 8) | link_id);

        if ((status & 1u) != 0u) {
            result = 0u;
        } else {
            r_lld_con_rx_sync_time_update(link_id, env);

            if ((status & 8u) != 0u) {
                result = 0u;
            } else {
                M32(e + 88u) = M32(e + 80u);

                if ((status & 0x66u) == 0u) {
                    if ((status & 0x10u) != 0u) {
                        r_ble_log_internal_x1(0x80c3010eu,
                                              (index << 24) |
                                              (link_id << 16) | status);
                        M16(e + 132u) = (uint16_t)(M16(e + 132u) | 0x80u);
                        M8(e + 143u) = 2u;
                    } else {
                        M16(e + 132u) = (uint16_t)(M16(e + 132u) | 0x4000u);
                        uintptr_t cs = r_emi_get_mem_addr_by_offset(0x400u);
                        M16(e + 152u) = M16(cs + cs_offset);

                        uint32_t llid = header & 3u;
                        if (length != 0u && llid != 0u) {
                            if (length > 4u && (M16(e + 132u) & 0x20u) != 0u)
                                length -= 4u;

                            if (r_lld_con_rx_llcp_check(link_id, env, llid,
                                                        length) == 0u) {
                                uintptr_t base =
                                    r_emi_get_mem_addr_by_offset(0x1000u);
                                M16(base + desc + 18u) = 0u;
                            }
                        }
                    }
                }
            }
        }

        r_lld_rxdesc_free(r_lld_con_rx_channel_assess_hack(env, result));
    }
}
