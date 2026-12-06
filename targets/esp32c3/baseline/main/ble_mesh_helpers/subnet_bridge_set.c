/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *brc_srv;

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_get_directed_forwarding_state(uint16_t net_idx);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern int bt_mesh_directed_update_dependent_node(void *subnet,
                                                  unsigned int operation,
                                                  uint16_t address,
                                                  unsigned int count);
extern int send_subnet_bridge_status(void *model, void *ctx);
extern int bt_mesh_lib_log_error(const char *format, ...);

/*
 * The listing gives the literal labels but not their contents.
 * The replacement link must expose the original literals under these names.
 */

typedef const unsigned char *(*bridge_entry_fn)(void *srv, uint8_t index);

_Static_assert(sizeof(bridge_entry_fn) == 4, "requires the RV32 ILP32 ABI");

static uint16_t load_u16(const void *src)
{
    uint16_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

static uint32_t load_u32(const void *src)
{
    uint32_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

int subnet_bridge_set(void *model, void *ctx, void *buf)
{
    uint8_t state = bt_mesh_ext_buf_simple_pull_u8(buf);

    if (state > 1)
        return bt_mesh_lib_log_error("Invalid subnet_bridge 0x%04x", (int)state);

    unsigned char *srv = brc_srv;
    if (srv[4] != state) {
        srv[4] = state;

        uint32_t flags = load_u32(bt_mesh_ext_config_get());
        if (((flags >> 21) & ((uint32_t)state ^ 1u)) != 0) {
            for (unsigned int i = 0; ; ++i) {
                const unsigned char *config = bt_mesh_ext_config_get();
                if (i >= load_u16(config + 20))
                    break;

                const unsigned char *funcs = bt_mesh_ext_funcs_get();
                bridge_entry_fn get_entry;
                memcpy(&get_entry, funcs + 668, sizeof get_entry);

                const unsigned char *entry = get_entry(brc_srv, (uint8_t)i);
                if (entry[0] == 0)
                    continue;

                unsigned int middle = entry[2];
                uint16_t net_idx1 =
                    (uint16_t)(((middle & 0x0fu) << 8) | entry[1]);
                uint16_t net_idx2 =
                    (uint16_t)(((unsigned int)entry[3] << 4) | (middle >> 4));

                if (bt_mesh_get_directed_forwarding_state(net_idx1) == 1) {
                    void *subnet = bt_mesh_ext_subnet_get(net_idx1);
                    uint16_t address = load_u16(entry + 6);
                    if (bt_mesh_directed_update_dependent_node(
                            subnet, 0, address, 1) != 0)
                        bt_mesh_lib_log_error("Failed to update dependent node");
                }

                if (bt_mesh_get_directed_forwarding_state(net_idx2) == 1) {
                    void *subnet = bt_mesh_ext_subnet_get(net_idx2);
                    uint16_t address = load_u16(entry + 4);
                    if (bt_mesh_directed_update_dependent_node(
                            subnet, 0, address, 1) != 0)
                        bt_mesh_lib_log_error("Failed to update dependent node");
                }
            }
        }
    }

    return send_subnet_bridge_status(model, ctx);
}
