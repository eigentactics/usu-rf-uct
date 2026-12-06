/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_is_root;
extern const char *discnx_reason_id2str(uint32_t reason);

typedef void (*mesh_log_fn)(int level, const char *tag,
                            const char *format, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t mesh_nwk_change_layer(uint32_t reason, uint32_t layer)
{
    static const char tag[] = "mesh";
    static const char format[] =
        "I (%d) %s: [%s]looking for a new parent, [L:%d]try layer:%d\n";

    const uint32_t try_layer = layer != 0 ? layer - 1u : 0u;

    if (g_log_level > 2u) {
        void **const osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_fn const log = (mesh_log_fn)osi[332u / 4u];
            if (log != 0) {
                mesh_log_timestamp_fn const timestamp =
                    (mesh_log_timestamp_fn)osi[340u / 4u];
                const uint32_t time = timestamp();
                const char *const reason_text = discnx_reason_id2str(reason);
                const uint32_t logged_layer =
                    layer < g_mesh_max_layer ? try_layer : 2u;

                log(3, tag, format, (int32_t)time, tag, reason_text,
                    (int32_t)layer, (int32_t)logged_layer);
            }
        }
    }

    if (reason == 103u ||
        *(const unsigned char *)&g_mesh_is_root != 0 ||
        layer < g_mesh_max_layer)
        return (uint16_t)try_layer;

    return 2u;
}
