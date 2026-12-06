/* Coordinator fix (Claude) of the Sol worker submission ports/esp32s3/oracle/candidates/sol/pilot-02a/coex_schm_is_loop_allowed.c: only the access widths of coex_schm_env changed (round 12 observes RAM access width): its declaration gains __attribute__((aligned(4))), its real alignment; otherwise byte-for-byte the worker's code. */
#include <stdint.h>

extern uint8_t coex_schm_env[64] __attribute__((aligned(4)));

uint32_t coex_schm_is_loop_allowed(void)
{
    uint16_t field_at_6 = *(const volatile uint16_t *)(const void *)(coex_schm_env + 6);
    uint32_t field_at_8 = *(const volatile uint32_t *)(const void *)(coex_schm_env + 8);
    uint16_t field_at_56 = *(const volatile uint16_t *)(const void *)(coex_schm_env + 56);
    uint16_t field_at_60 = *(const volatile uint16_t *)(const void *)(coex_schm_env + 60);

    unsigned int count = (field_at_6 != 0) + (field_at_8 != 0)
                       + (field_at_56 != 0) + (field_at_60 != 0);

    return count >= 2;
}
