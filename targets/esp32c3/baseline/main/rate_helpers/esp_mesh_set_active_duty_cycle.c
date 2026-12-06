/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_is_root;
extern uint8_t esp_mesh_ps_duty[];
extern void **g_osi_funcs_p;

extern int wifi_init_completed(void);
extern void wifi_log(int, int, int, const char *, ...);
extern int wifi_mesh_ps_duty_cycle_set_process(void *);
extern int ieee80211_ioctl(void *);

struct mesh_duty_ioctl_cmd {
    uint8_t opcode;
    uint8_t reserved_1[3];
    int (*process)(void *);
    uint16_t flag;
    uint8_t status;
    uint8_t reserved_11;
    uint32_t value;
    uint8_t reserved_16[4];
    void *arg;
};

_Static_assert(sizeof(struct mesh_duty_ioctl_cmd) == 24, "ioctl command size");
_Static_assert(offsetof(struct mesh_duty_ioctl_cmd, process) == 4, "process offset");
_Static_assert(offsetof(struct mesh_duty_ioctl_cmd, flag) == 8, "flag offset");
_Static_assert(offsetof(struct mesh_duty_ioctl_cmd, status) == 10, "status offset");
_Static_assert(offsetof(struct mesh_duty_ioctl_cmd, value) == 12, "value offset");
_Static_assert(offsetof(struct mesh_duty_ioctl_cmd, arg) == 20, "argument offset");

int esp_mesh_set_active_duty_cycle(int duty, uint8_t mode)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (duty <= 0 || (duty > 100 && duty != 255))
        return 258;

    if ((mode & 0x80u) != 0) {
        wifi_log(1, 0x10000, 3, "(ps)set duty type, error, not accept MESH_PS_NETWORK_DUTY_MASTER");
        return 258;
    }

    if (g_mesh_is_root == 0 &&
        esp_mesh_ps_duty[1] == duty &&
        esp_mesh_ps_duty[0] == mode)
        return 0;

    _Alignas(uint32_t) uint8_t arg[16] = {mode, (uint8_t)duty};
    void *(*zalloc)(size_t) =
        (void *(*)(size_t))g_osi_funcs_p[372 / sizeof(void *)];

    struct mesh_duty_ioctl_cmd *cmd = zalloc(sizeof(*cmd));
    if (cmd == NULL)
        return 257;

    cmd->opcode = 76;
    cmd->process = wifi_mesh_ps_duty_cycle_set_process;
    cmd->flag = 1;
    cmd->status = 0;
    cmd->value = 0;
    cmd->arg = arg;

    return ieee80211_ioctl(cmd);
}
