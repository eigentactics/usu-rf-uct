/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;

extern void *memcpy(void *dst, const void *src, size_t n);
extern const char *bt_hex(const void *buf, size_t len);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

extern void *bt_mesh_ext_net_get_dev_key(void);
extern void *bt_mesh_ext_net_get_dev_key_ca(void);
extern const uint32_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_copy_comp_128_to_0(void);
extern void bt_mesh_copy_metadata_128_to_0(void);
extern void bt_mesh_ext_comp_provision(uint16_t addr);
extern void bt_mesh_ext_net_set_seq(uint32_t seq);
extern void bt_mesh_ext_tx_reset(void);
extern void bt_mesh_ext_rx_reset(void);
extern uint32_t bt_mesh_ext_net_get_rpl_count(void);
extern uint16_t bt_mesh_ext_net_get_rpl_src(uint16_t idx);
extern uint32_t bt_mesh_ext_elem_count(void);
extern void bt_mesh_ext_net_reset_rpl(uint16_t idx);

extern uint8_t nppi_status __asm__("nppi_status.3");
extern uint16_t new_address __asm__("new_address.2");
extern uint8_t new_dev_key[16] __asm__("new_dev_key.1");
extern uint8_t refresh __asm__("refresh.0");

int bt_mesh_nppi_provision(uint8_t status, uint16_t address,
                           const uint8_t *dev_key, uint8_t stage)
{
    uint8_t pending;

    if (stage != 0u) {
        void *copied;
        nppi_status = status;
        new_address = address;
        copied = memcpy(new_dev_key, dev_key, 16u);
        refresh = 1u;
        bt_mesh_lib_log_info("Preload:Npi:%d:Adr:%04x:NDevKey:%s", status, address, bt_hex(copied, 16u));
        return 0;
    }

    if (refresh == 0u) {
        bt_mesh_lib_log_warn("Didn't Receive Complete NPPI Procedure");
        return 0;
    }

    bt_mesh_lib_log_info("NPPI Procedure 0x%02x complete", nppi_status);
    bt_mesh_lib_log_info("Primary Element: 0x%04x", new_address);
    bt_mesh_lib_log_info("DevKey %s", bt_hex(new_dev_key, 16u));

    pending = nppi_status;
    switch (pending) {
    case 0u:
    case 2u:
        memcpy(bt_mesh_ext_net_get_dev_key_ca(), new_dev_key, 16u);
        if (pending == 2u) {
            bt_mesh_copy_comp_128_to_0();
            bt_mesh_copy_metadata_128_to_0();
            bt_mesh_ext_comp_provision(new_address);
        }
        if ((bt_mesh_ext_config_get()[0] & (1u << 13)) != 0u) {
            void (*fn)(void) = *(void (* const *)(void))(bt_mesh_ext_funcs_get() + 296);
            fn();
        }
        break;

    case 1u: {
        uint16_t first_addr;
        uint32_t i;

        bt_mesh_ext_comp_provision(new_address);
        memcpy(bt_mesh_ext_net_get_dev_key(), new_dev_key, 16u);
        bt_mesh_ext_net_set_seq(0u);
        bt_mesh_ext_tx_reset();
        bt_mesh_ext_rx_reset();

        first_addr = new_address;
        for (i = 0u; i < bt_mesh_ext_net_get_rpl_count(); i++) {
            uint16_t idx = (uint16_t)i;
            uint32_t src = bt_mesh_ext_net_get_rpl_src(idx);
            uint32_t end;

            if (src < (uint32_t)first_addr) {
                continue;
            }
            src = bt_mesh_ext_net_get_rpl_src(idx);
            end = (uint32_t)first_addr + bt_mesh_ext_elem_count();
            if ((int32_t)src >= (int32_t)end) {
                continue;
            }
            if ((bt_mesh_ext_config_get()[0] & (1u << 13)) != 0u) {
                void (*store_rpl)(uint32_t) = *(void (* const *)(uint32_t))(bt_mesh_ext_funcs_get() + 304);
                store_rpl(bt_mesh_ext_net_get_rpl_src(idx));
            }
            bt_mesh_ext_net_reset_rpl(idx);
        }

        if ((bt_mesh_ext_config_get()[0] & (1u << 14)) != 0u) {
            void (*fn268)(uint32_t) = *(void (* const *)(uint32_t))(bt_mesh_ext_funcs_get() + 268);
            fn268(0xffffu);
        }
        if ((bt_mesh_ext_config_get()[0] & (1u << 13)) != 0u) {
            void (*fn308)(void) = *(void (* const *)(void))(bt_mesh_ext_funcs_get() + 308);
            fn308();
            void (*fn312)(void) = *(void (* const *)(void))(bt_mesh_ext_funcs_get() + 312);
            fn312();
        }
        break;
    }

    default:
        break;
    }

    refresh = 0u;
    return 0;
}
