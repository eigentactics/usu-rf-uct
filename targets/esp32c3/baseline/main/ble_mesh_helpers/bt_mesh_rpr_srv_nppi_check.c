/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the log strings by relocation but does not
 * include their bytes. Supply nppi_lc2 through nppi_lc8 as link-visible
 * aliases for the corresponding original strings, or as arrays containing
 * their exact NUL-terminated bytes. If refresh_common_check is local in the
 * original object, it also needs a link-visible binding.
 *
 * The opaque arguments and the helper result are represented as RV32 ABI
 * words because their source-level types are not present in the listing.
 */
static const char nppi_lc2[] = "Device Key Refresh";
static const char nppi_lc3[] = "Node Comp Refresh";
extern const char nppi_lc8[];

extern uint16_t bt_mesh_ext_primary_addr(void);
extern uint32_t bt_mesh_ext_elem_count(void);
extern uint32_t refresh_common_check(uintptr_t, uintptr_t, uintptr_t);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);

/* Interpret a register word as signed without an out-of-range conversion. */
static int32_t rv32_signed(uint32_t word)
{
    if (word <= INT32_MAX)
        return (int32_t)word;
    return -1 - (int32_t)(UINT32_MAX - word);
}

uint32_t bt_mesh_rpr_srv_nppi_check(uint32_t procedure,
                                   uintptr_t arg1,
                                   uintptr_t arg2,
                                   uintptr_t arg3,
                                   uint16_t address,
                                   uint8_t *status)
{
    uint32_t result;

    if ((procedure & UINT32_C(0xfd)) == 0) {
        result = refresh_common_check(arg1, arg2, arg3);
        if (result != 0) {
            if (address == bt_mesh_ext_primary_addr())
                return result;

            uint16_t reported_primary = bt_mesh_ext_primary_addr();
            bt_mesh_lib_log_warn("NpiAddrNotComp:%04x:%04x", (int)address,
                                 (int)reported_primary);
        }

        bt_mesh_lib_log_error("Mismatch prov data for %s",
                              procedure == 0 ? nppi_lc2 : nppi_lc3);
        *status = 9;
        return 0;
    }

    uint32_t first_primary = bt_mesh_ext_primary_addr();
    uint32_t first_count = bt_mesh_ext_elem_count();
    uint32_t second_primary = bt_mesh_ext_primary_addr();
    uint32_t end = bt_mesh_ext_elem_count() + (uint32_t)address;

    if (rv32_signed(end) > 0x8000) {
        *status = 8;
        uint32_t reported_end = bt_mesh_ext_elem_count() + (uint32_t)address;
        bt_mesh_lib_log_warn("NpiAddrOf:%04x", rv32_signed(reported_end));
    } else {
        result = refresh_common_check(arg1, arg2, arg3);
        if (result == 0) {
            *status = 9;
        } else {
            if (address != 0 && address <= INT16_MAX) {
                uint16_t last =
                    (uint16_t)(first_primary - UINT32_C(1) + first_count);

                if (last < address)
                    return result;

                end = bt_mesh_ext_elem_count() + (uint32_t)address;
                if ((int32_t)second_primary >= rv32_signed(end))
                    return result;
            }

            *status = 9;
            uint32_t reported_count = bt_mesh_ext_elem_count();
            bt_mesh_lib_log_warn("NpiAdrOlap:Adr:%04x:OldAdr:%04x:ECnt:%d", (int)address,
                                 (int)second_primary, reported_count);
        }
    }

    bt_mesh_lib_log_error("Mismatch prov data for Node Address Refresh");
    return 0;
}
