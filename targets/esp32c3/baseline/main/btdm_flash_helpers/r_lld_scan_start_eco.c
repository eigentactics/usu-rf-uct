/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_lld_scan_start(uint32_t arg0, const void *params);
extern uintptr_t r_ble_ll_qa_config_get(void);
extern uintptr_t r_sdk_config_get_opts_ext(void);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_assert_err(const char *condition, const char *file, int line);
extern void r_ble_log_internal_x2(uint32_t id, uint32_t arg1, uint32_t arg2);
extern void r_ble_log_internal_x3(uint32_t id, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3);

extern volatile uint32_t lld_scan_env;

/* .LC0 ("lld_scan.c") and .LANCHOR0 of lld_scan.o, exported by the
   archive rewrite. */
extern const char scan_assert_file[] __asm__("w59_lld_scan_LC0");
extern unsigned char scan_anchor[] __asm__("w59_lld_scan_LANCHOR0");
extern void lld_rpa_renew_start(uint32_t own_addr_type);

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

static inline uint8_t load8(uintptr_t addr)
{
    return *(volatile const unsigned char *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(volatile const scan_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(volatile const scan_u32 *)addr;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile scan_u16 *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile scan_u32 *)addr = value;
}

/*
 * r_lld_scan_start_hook for mode 0 (retail: the local cold tail
 * r_lld_scan_start_hook.part.0.isra.0, which the archive rewrite removes).
 * skip is the first byte the hook reads; params is the scan parameter block.
 */
static void scan_start_hook(uint32_t skip, const void *params)
{
    uintptr_t env = lld_scan_env;

    if (skip == 0 && env != 0) {
        uintptr_t qa = r_ble_ll_qa_config_get();

        for (uintptr_t slot = env; slot != env + 8u; slot += 4u) {
            uintptr_t entry = load32(slot);
            if (entry == 0)
                continue;

            uint32_t index = load8(entry + 56u);
            uint32_t cs = 90u * index;
            uint16_t aa_lo = load16(qa + 20u);

            if (aa_lo != 0 && load16(qa + 22u) != 0) {
                *(volatile scan_u16 *)(r_emi_get_mem_addr_by_offset(1024u) + cs + 12u) = aa_lo;
                uint16_t aa_hi = load16(qa + 22u);
                *(volatile scan_u16 *)(r_emi_get_mem_addr_by_offset(1024u) + cs + 14u) = aa_hi;
            }

            uint16_t chan = load16(qa + 24u);
            if (chan != 0) {
                if ((chan & 0xc0u) != 0)
                    r_assert_err(0, scan_assert_file, 975);
                uint16_t old = load16(r_emi_get_mem_addr_by_offset(1024u) + cs + 22u);
                *(volatile scan_u16 *)(r_emi_get_mem_addr_by_offset(1024u) + cs + 22u) =
                    (uint16_t)((old & 0xffc0u) | (uint8_t)chan);
            }

            uint16_t f22 = load16(r_emi_get_mem_addr_by_offset(1024u) + cs + 22u);
            uint16_t f12 = load16(r_emi_get_mem_addr_by_offset(1024u) + cs + 12u);
            uint16_t f14 = load16(r_emi_get_mem_addr_by_offset(1024u) + cs + 14u);
            r_ble_log_internal_x2(0x40010139u, ((uint32_t)f12 << 16) | f22,
                                  (index << 16) | f14);
        }
    }

    lld_rpa_renew_start(load8((uintptr_t)params + 18u));
}

uint32_t r_lld_scan_start_eco(uint32_t arg0, const void *params)
{
    const uintptr_t control_reg = 0x60031124u;
    const uintptr_t field_reg = 0x60031364u;
    const uint32_t field_mask = 0x1ffu;
    uint32_t status = r_lld_scan_start(arg0, params);

    if (status == 0) {
        uint16_t field = load16(r_ble_ll_qa_config_get() + 32u);

        if (field != 0 ||
            load16(r_sdk_config_get_opts_ext() + 20u) != 0) {
            store32(control_reg, 0x10001u);
            if (field == 0)
                field = load16(r_sdk_config_get_opts_ext() + 20u);

            if (((uint32_t)field & ~field_mask) != 0)
                r_assert_err(0, scan_assert_file, 0x29ed);

            uint32_t old = load32(field_reg);
            store32(field_reg, (old & ~field_mask) | field);
        }

        if (lld_scan_env != 0) {
            for (uint32_t i = 0; i < 2; ++i) {
                uintptr_t env = lld_scan_env;
                uintptr_t entry = load32(env + 4u * i);
                if (entry == 0)
                    continue;

                uint32_t index = load8(entry + 56u);
                uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
                uintptr_t offset = 90u * index;
                uint16_t flags = load16(base + offset);

                base = r_emi_get_mem_addr_by_offset(1024u);
                uint32_t saved = load32(entry + 4u);
                store16(base + offset, (uint16_t)(flags & ~0x20u));
                store32((uintptr_t)scan_anchor + 4u * i, saved);

                index = load8(entry + 56u);
                base = r_emi_get_mem_addr_by_offset(1024u);
                uint16_t lo = load16(base + 90u * index + 20u);

                index = load8(entry + 56u);
                base = r_emi_get_mem_addr_by_offset(1024u);
                uint32_t log_index = load8(entry + 56u);
                uint16_t hi = load16(base + 90u * index + 44u);

                r_ble_log_internal_x2(0x4001013au,
                                      ((uint32_t)hi << 16) | lo,
                                      log_index);
            }
        }
    }

    scan_start_hook(status, params);
    uint32_t control = load32(control_reg);
    uint32_t field_bits = load32(field_reg);
    uint32_t param_byte = load8((uintptr_t)params + 7u);
    r_ble_log_internal_x3(0x4001013bu, control, field_bits & field_mask,
                          (status << 16) | (param_byte << 8) | arg0);
    return status;
}
