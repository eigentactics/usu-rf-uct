/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t coex_schm_env[64] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);
extern uint32_t coex_schm_is_loop_allowed(void);
extern void coex_dbg_output(uint32_t, uint32_t);
extern void **g_coa_funcs_p;

#define ENV16(off) (*(uint16_t *)(coex_schm_env + (off)))
#define ENV32(off) (*(uint32_t *)(coex_schm_env + (off)))
#define SLOT(off, type) ((type)g_coa_funcs_p[(off) / 4])

static int status_allows_loop(uint16_t status)
{
    return status == 1 || status == 2 || status == 64;
}

int coex_schm_change_phase(uint32_t restart)
{
    void (*first)(uint32_t) = 0;
    void (*second)(uint32_t) = 0;
    int result = -1;

    if (coex_schm_lock() != 0)
        return -1;
    const uint8_t *scheme = (const uint8_t *)ENV32(0);
    if (scheme != 0) {
        uint32_t reset = restart;
        int proceed = 1;

        if (restart == 0 && (int)coex_schm_env[4] >= (int)scheme[0] - 1) {
            if (!status_allows_loop(ENV16(6))) {
                proceed = 0;
            } else {
                reset = coex_schm_is_loop_allowed();
                proceed = reset != 0;
            }
        }
        if (proceed) {
            uint8_t index = 0;
            int arm = 1;

            SLOT(0x34, void (*)(void *))(coex_schm_env + 32);
            if (reset == 0)
                index = (uint8_t)(coex_schm_env[4] + 1);
            coex_schm_env[4] = index;
            if ((int)index == (int)scheme[0] - 1) {
                if (!status_allows_loop(ENV16(6)))
                    arm = 0;
                else if (coex_schm_is_loop_allowed() == 0)
                    arm = 0;
            }
            if (arm)
                SLOT(0x40, void (*)(void *, uint32_t, uint32_t))(coex_schm_env + 32,
                                                                scheme[1] * ENV32(12) * scheme[2 + 4 * index], 0);
            const uint8_t *phase = (const uint8_t *)ENV32(0) + 4 * coex_schm_env[4];
            if (phase[3] != 0)
                first = (void (*)(uint32_t))ENV32(52);
            if (phase[4] != 0 || phase[5] != 0)
                second = (void (*)(uint32_t))ENV32(20);
            result = 0;
        }
    }
    coex_schm_unlock();
    coex_dbg_output(4, 2);
    if (first)
        first(0);
    if (second)
        second(0);
    return result;
}
