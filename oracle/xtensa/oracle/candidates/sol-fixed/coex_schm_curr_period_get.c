/* Coordinator fix (Claude) of the Sol worker submission ports/esp32s3/oracle/candidates/sol/pilot-02a/coex_schm_curr_period_get.c: only the access widths of coex_schm_env changed (round 12 observes RAM access width): its declaration gains __attribute__((aligned(4))), its real alignment; otherwise byte-for-byte the worker's code. */
#include <stdint.h>

extern uint8_t coex_schm_env[64] __attribute__((aligned(4)));
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);

uint32_t coex_schm_curr_period_get(void)
{
    uint32_t period = 1;

    if (coex_schm_lock() == 0) {
        const volatile uint8_t *scheme =
            *(uint8_t *const volatile *)(const void *)coex_schm_env;

        if (scheme != 0) {
            period = scheme[1];
        }

        coex_schm_unlock();
    }

    return period;
}
