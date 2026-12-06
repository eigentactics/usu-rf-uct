/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int UartGetCmdLn(char *line);
extern void remove_head_newline(char *line, char **start);
extern int cmd_parse(char *start, char *command, int *argc, uint32_t *args);
extern int phy_printf(const char *format, ...);

/* Use a non-builtin C name to retain the external strcmp calls. */
extern int compare_command(const char *, const char *) __asm__("strcmp");

__attribute__((weak))
uint32_t esp_phy_getstopcmd(void)
{
    _Alignas(4) char line[56];
    _Alignas(4) char command[32];
    uint32_t args[10];
    int argc;
    char *start;

    if (UartGetCmdLn(line) != 0)
        return 1;

    start = line;
    remove_head_newline(line, &start);

    if (cmd_parse(start, command, &argc, args) == 0) {
        if (compare_command(command, "CmdStop") == 0 ||
            compare_command(command, "cmdstop") == 0)
            return 0;

        if (compare_command(command, "CmdStatus") == 0 ||
            compare_command(command, "cmdstatus") == 0)
            return 3;
    }

    phy_printf(" Plz run CmdStop to exit current cmd!\n");
    return 1;
}
