/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t adv_evt_prop2type[];
extern uint8_t co_rate_to_phy[];
extern void *p_llm_env;

extern uint32_t lld_priv_rpa_res(uint8_t *, uint8_t *, uint16_t *);
extern uint32_t llm_scan_check_mesh_adv_data(const uint8_t *, uint32_t);
extern void llm_adv_reports_list_remove(const uint8_t *, uint32_t, uint32_t,
                                        uint32_t, uint32_t, uint32_t);

extern uint8_t *r_emi_get_mem_addr_by_offset(uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern uint32_t r_llm_adv_rep_flow_control_check_eco(uint8_t *, uint8_t *);
extern uint32_t r_llm_adv_rep_flow_control_update_eco(uint8_t *, uint8_t *);
extern const uint8_t *r_llm_le_scan_duplicate_opt_get(void);
extern uint32_t r_llm_adv_reports_list_check(const uint8_t *, uint32_t,
                                             uint32_t, uint32_t, uint32_t,
                                             uint32_t);
extern uint8_t *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_hci_send_2_host(uint8_t *);
extern void r_ble_util_buf_rx_free(uint32_t, uint32_t);

/* Keep the explicit library calls, including calls with a zero length. */
extern void *report_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *report_fill(void *, int, size_t) __asm__("memset");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t load16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline uint8_t *load_pointer(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

static inline uint8_t *report_data(const uint8_t *p, uint32_t offset)
{
    return (uint8_t *)(uintptr_t)(load32(p + 36) + offset);
}

static inline uint16_t resolving_flags(uint32_t entry_offset)
{
    return *(const volatile alias_u16 *)(r_emi_get_mem_addr_by_offset(0x0c60) +
                                         entry_offset);
}

uint32_t f_lld_adv_rep_ind_handler_hack(uint32_t unused, uint32_t parameter)
{
    struct {
        uint16_t padding;
        uint16_t resolving_address;
        uint8_t advertiser[8];
        uint8_t local_rpa[8];
        uint8_t peer_rpa[8];
        uint8_t target[8];
    } __attribute__((__aligned__(4))) addresses = {0};

    uint8_t *const report = (uint8_t *)(uintptr_t)parameter;
    const uint32_t primary_phy = co_rate_to_phy[report[25]];
    const uint32_t activity_id = report[20];
    uint8_t *const activity =
        load_pointer(load_pointer((const uint8_t *)p_llm_env + 8) +
                     68u * activity_id);
    uint32_t advertiser_type = report[23];
    uint32_t target_type = 0;

    (void)unused;

    if (advertiser_type != 255) {
        addresses.resolving_address = load16(report + 2);
        uint32_t resolved = 0;
        if ((report[21] & 4) && report[19] && !report[0] && report[1]) {
            resolved = lld_priv_rpa_res(report + 4, report + 10,
                                        &addresses.resolving_address);
        }

        const uint32_t entry_offset = addresses.resolving_address
            ? 52u * (uint8_t)(((uint32_t)addresses.resolving_address -
                               0x0c60u) / 52u)
            : 0;

        if (resolved) {
            advertiser_type = (resolving_flags(entry_offset) & 1u) | 2u;
            report_copy(addresses.peer_rpa, report + 4, 6);
        }

        if (!addresses.resolving_address) {
            report_copy(addresses.advertiser, report + 4, 6);
        } else {
            if (resolving_flags(entry_offset) & 2) {
                report_copy(addresses.advertiser,
                            r_emi_get_mem_addr_by_offset((uint16_t)
                                (addresses.resolving_address + 24u)), 6);
            }
            if (resolving_flags(entry_offset) & 0x80) {
                report_copy(addresses.local_rpa,
                            r_emi_get_mem_addr_by_offset((uint16_t)
                                (addresses.resolving_address + 46u)), 6);
            }

            if (report[0] || (report[21] & 6) != 4) {
                if (resolving_flags(entry_offset) & 8) {
                    report_copy(addresses.peer_rpa,
                                r_emi_get_mem_addr_by_offset((uint16_t)
                                    (addresses.resolving_address + 18u)), 6);
                }
                if ((resolving_flags(entry_offset) & 8) ||
                    (resolving_flags(entry_offset) & 0x80)) {
                    advertiser_type = resolving_flags(entry_offset) & 1u;
                    if (report[23] == 1 && (report[9] & 0xc0) == 0x40)
                        advertiser_type |= 2u;
                }
            }
        }

        if (report[21] & 4) {
            if (report[1]) {
                target_type = activity[0] & 1u;
                if (report[24] == 1 && (report[15] & 0xc0) == 0x40)
                    target_type |= 2u;
                report_copy(addresses.target,
                            (const uint8_t *)p_llm_env + 12, 6);
            } else {
                report_copy(addresses.target, report + 10, 6);
                target_type = report[24];
                if (target_type && (report[15] & 0xc0) != 0xc0)
                    target_type = 254;
            }
        }
    }

    if (r_llm_adv_rep_flow_control_check_eco(report, addresses.advertiser))
        goto release;

    if ((primary_phy & 253u) != 1)
        r_assert_err(0, "llm_scan.c", 1931);

    if ((report[21] & 4) && (addresses.target[5] & 0xc0) == 0x40 &&
        target_type == 254 && activity[1] <= 1)
        goto release;

    {
        const uint32_t flags = ((const uint8_t *)p_llm_env)[212];
        if (flags & 1) {
            const unsigned shift = primary_phy == 1 ? 2 : 4;
            const uint32_t previous = (flags >> shift) & 3u;
            uint32_t duplicate;

            if (previous) {
                duplicate = previous == 2;
            } else {
                const uint8_t *config = r_llm_le_scan_duplicate_opt_get();
                uint8_t *env = p_llm_env;
                int mesh = 0;

                if (env[215] == 2 && config[8]) {
                    const uint32_t properties = report[21];
                    const uint8_t saved_flags = env[212];
                    const uint32_t status = report[22];
                    if (properties & 16) {
                        mesh = 1;
                    } else if (!status) {
                        const uint32_t length = report[32];
                        if (length > 4) {
                            mesh = llm_scan_check_mesh_adv_data(
                                report_data(report, report[40]), length) != 0;
                        }
                    }
                    if (mesh)
                        env[212] = saved_flags | 0x40u;
                }

                duplicate = 0;
                if (!mesh) {
                    env[212] &= (uint8_t)~0x40u;
                    const uint32_t adi = report[18] ? load16(report + 16) : 0;
                    const uint32_t sid = report[18] ? adi >> 12 : 255;
                    duplicate = r_llm_adv_reports_list_check(
                        addresses.advertiser, advertiser_type, report[21],
                        sid, adi & 0xfffu, load16(report + 30));
                }
            }

            const uint32_t status = report[22];
            uint32_t next = 0;
            if (status == 1) {
                next = (uint8_t)(duplicate + 1u);
            } else if (!duplicate && status == 2) {
                const uint32_t adi = report[18] ? load16(report + 16) : 0;
                const uint32_t sid = report[18] ? adi >> 12 : 255;
                llm_adv_reports_list_remove(
                    addresses.advertiser, advertiser_type, report[21],
                    sid, adi & 0xfffu, load16(report + 30));
            }

            uint8_t *env = p_llm_env;
            env[212] = (uint8_t)((env[212] & ~(3u << shift)) | (next << shift));
            if (duplicate)
                goto release;
        }
    }

    if (r_llm_adv_rep_flow_control_update_eco(report, addresses.advertiser))
        goto release;

    {
        if (((const uint8_t *)p_llm_env)[215] == 1) {
            uint8_t *event;
            if ((report[21] & 4) && (addresses.target[5] & 0xc0) == 0x40 &&
                target_type == 254) {
                event = r_ke_msg_alloc(0x1104, 0, 62, 18);
                event[0] = 11;
                event[1] = 1;
                const uint8_t rssi = report[28];
                event[2] = 1;
                event[17] = rssi;
                event[3] = (uint8_t)advertiser_type;
                report_copy(event + 4, addresses.advertiser, 6);
                event[10] = 1;
                report_copy(event + 11, addresses.target, 6);
            } else {
                event = r_ke_msg_alloc(0x1104, 0, 62, 43);
                event[0] = 2;
                event[1] = 1;
                const uint8_t event_type = adv_evt_prop2type[report[21]];
                event[3] = (uint8_t)advertiser_type;
                event[2] = event_type;
                report_copy(event + 4, addresses.advertiser, 6);
                const uint32_t length = report[32];
                event[10] = (uint8_t)length;
                report_copy(event + 11, report_data(report, report[40]), length);
                const uint32_t copied = report[32];
                report_fill(event + 11 + copied, 0, 31u - copied);
                event[42] = report[28];
            }
            r_hci_send_2_host(event);
        } else {
            uint8_t remaining = report[32];
            uint8_t offset = report[40];

            do {
                const uint32_t length = remaining > 229 ? 229u : remaining;
                uint8_t *event = r_ke_msg_alloc(0x1104, 0, 62, 256);
                store16(event, 269);
                store16(event + 2, report[21]);

                if (remaining <= 229) {
                    const uint32_t status = report[22];
                    if ((status << 5) & ~0x60u)
                        r_assert_param(96, status, "llm_scan.c", 2109);
                }

                const uint32_t properties = load16(event + 2) & ~0x60u;
                const uint32_t status_bits =
                    remaining > 229 ? 32u : (uint32_t)report[22] << 5;
                store16(event + 2, (uint16_t)(properties | status_bits));
                event[4] = (uint8_t)advertiser_type;
                report_copy(event + 5, addresses.advertiser, 6);
                event[11] = co_rate_to_phy[report[25]];
                event[12] = co_rate_to_phy[report[26]];
                event[13] = report[18] ? (uint8_t)(load16(report + 16) >> 12)
                                       : 255;
                event[14] = report[27];
                const int correction =
                    (int16_t)load16((const uint8_t *)p_llm_env + 200) / 10;
                event[15] = (uint8_t)(correction + report[28]);
                const uint16_t interval = load16(report + 30);
                event[18] = (uint8_t)target_type;
                store16(event + 16, interval);
                report_copy(event + 19, addresses.target, 6);
                event[25] = (uint8_t)length;
                report_copy(event + 26, report_data(report, offset), length);
                report_fill(event + 26 + length, 0, 229u - length);

                offset = (uint8_t)(offset + length);
                remaining = (uint8_t)(remaining - length);
                r_hci_send_2_host(event);
            } while (remaining);
        }
    }

release:
    if (report[32])
        r_ble_util_buf_rx_free(load16(report + 34), load32(report + 36));
    return 0;
}
