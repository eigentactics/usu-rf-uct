/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "scan_getter_probe.h"

#include <stdatomic.h>
#include <stdio.h>

#include "esp_attr.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "scan_queue_abi.h"

enum { MAX_NODES = 3, BLOCKS_PER_NODE = 3, MAX_BLOCKS = MAX_NODES * BLOCKS_PER_NODE };
enum { QUEUE_TAIL = QUEUE_HEAD_OFFSET + 4, OPTIONAL_FIRST = 52, OPTIONAL_SECOND = 56 };

_Static_assert(sizeof(wifi_ap_record_t) == 92, "pinned public scan record");
_Static_assert(offsetof(wifi_osi_funcs_t, _free) == 176, "pinned Wi-Fi release callback");

// The public API passes a 24-byte ioctl request with the output pointer at +20.
extern esp_err_t wifi_get_ap_record_process(const void *request);

static wifi_osi_funcs_t test_osi;
static void (*underlying_free)(void *);
static atomic_bool watching;
static _Atomic(uintptr_t) pending[MAX_BLOCKS];
static unsigned freed, freed_under_lock;
static uintptr_t node_ids[MAX_NODES];
static bool observe_dequeue;
static unsigned before_count, observed_before_decrement;
static const uint8_t *expected_next;
#ifdef C3_CLEAR_BSS_PROBE
extern void clear_bss_queue(void);
static _Atomic(TaskHandle_t) clear_task;
static int32_t (*underlying_lock)(void *);
static int32_t (*underlying_unlock)(void *);
struct clear_event {
    char op;
    int head, tail;
    unsigned count;
    bool locked;
};
static struct clear_event clear_events[MAX_NODES + 2];
static unsigned clear_event_count;
static int node_id(const uint8_t *ptr);

static void IRAM_ATTR observe_clear(char op)
{
    TaskHandle_t task = atomic_load(&clear_task);
    if (task == NULL || xPortInIsrContext() || xTaskGetCurrentTaskHandle() != task) {
        return;
    }
    unsigned index = clear_event_count++;
    if (index < sizeof(clear_events) / sizeof(clear_events[0])) {
        const uint8_t *tail = load_pointer(g_ic + QUEUE_TAIL);
        clear_events[index] = (struct clear_event){
            op, node_id(load_pointer(g_ic + QUEUE_HEAD_OFFSET)),
            tail == g_ic + QUEUE_HEAD_OFFSET ? 0 : tail == NULL ? -1 : node_id(tail),
            scannum, xSemaphoreGetMutexHolder(g_wifi_global_lock) == task
        };
    }
}

static int32_t IRAM_ATTR observe_lock(void *mutex)
{
    int32_t result = underlying_lock(mutex);
    if (mutex == g_wifi_global_lock) {
        observe_clear('L');
    }
    return result;
}

static int32_t IRAM_ATTR observe_unlock(void *mutex)
{
    if (mutex == g_wifi_global_lock) {
        observe_clear('U');
    }
    return underlying_unlock(mutex);
}
#endif
#ifdef C3_FREE_BSS_PROBE
// Fixture IDs N, A, B denote the node and its allocations at +52 and +56.
static atomic_bool record_release_order;
static unsigned release_count, null_releases;
static char release_order[BLOCKS_PER_NODE + 1];
static _Atomic(TaskHandle_t) null_case_task;
static unsigned null_case_frees;
extern void free_bss_info(void *entry);
#endif

static void IRAM_ATTR observe_free(void *ptr)
{
#ifdef C3_FREE_BSS_PROBE
    TaskHandle_t caller = atomic_load(&null_case_task);
    if (caller != NULL && !xPortInIsrContext() && xTaskGetCurrentTaskHandle() == caller) {
        ++null_case_frees;
    }
    if (ptr == NULL && atomic_load(&record_release_order) && !xPortInIsrContext() &&
        xSemaphoreGetMutexHolder(g_wifi_global_lock) == xTaskGetCurrentTaskHandle()) {
        ++null_releases;
    }
#endif
    if (ptr != NULL && atomic_load(&watching)) {
        for (unsigned i = 0; i < MAX_BLOCKS; ++i) {
            if (atomic_load(&pending[i]) == (uintptr_t)ptr) {
                // Forget this allocation before its address can be reused by another ioctl.
                atomic_store(&pending[i], 0);
                freed |= 1u << i;
#ifdef C3_CLEAR_BSS_PROBE
                if (i % BLOCKS_PER_NODE == 0) {
                    observe_clear((char)('1' + i / BLOCKS_PER_NODE));
                }
#endif
#ifdef C3_FREE_BSS_PROBE
                if (atomic_load(&record_release_order) && release_count < BLOCKS_PER_NODE) {
                    release_order[release_count++] = i == 0 ? 'N' : i == 1 ? 'A' : 'B';
                }
#endif
                if (xSemaphoreGetMutexHolder(g_wifi_global_lock) == xTaskGetCurrentTaskHandle()) {
                    freed_under_lock |= 1u << i;
                    if (observe_dequeue && scannum == before_count &&
                        load_pointer(g_ic + QUEUE_HEAD_OFFSET) == expected_next) {
                        ++observed_before_decrement;
                    }
                }
                break;
            }
        }
    }
    underlying_free(ptr);
}

void scan_getter_probe_init(wifi_init_config_t *config)
{
    test_osi = *config->osi_funcs;
    underlying_free = test_osi._free;
    test_osi._free = observe_free;
#ifdef C3_CLEAR_BSS_PROBE
    underlying_lock = test_osi._mutex_lock;
    underlying_unlock = test_osi._mutex_unlock;
    test_osi._mutex_lock = observe_lock;
    test_osi._mutex_unlock = observe_unlock;
#endif
    config->osi_funcs = &test_osi;
}

static int node_id(const uint8_t *ptr)
{
    if (ptr == NULL) {
        return 0;
    }
    for (unsigned i = 0; i < MAX_NODES; ++i) {
        if ((uintptr_t)ptr == node_ids[i]) {
            return (int)i + 1;
        }
    }
    return -1;
}

static bool seed_queue(unsigned count, unsigned optional_mask)
{
    uint8_t *blocks[MAX_BLOCKS] = {0};
    atomic_store(&watching, false);
    memset(node_ids, 0, sizeof(node_ids));
    for (unsigned i = 0; i < MAX_BLOCKS; ++i) {
        atomic_store(&pending[i], 0);
    }
    freed = freed_under_lock = 0;
    for (unsigned i = 0; i < count * BLOCKS_PER_NODE; ++i) {
        unsigned slot = i % BLOCKS_PER_NODE;
        if (slot != 0 && !(optional_mask & (1u << (slot - 1)))) {
            continue;
        }
        blocks[i] = test_osi._wifi_zalloc(slot == 0 ? BSS_NODE_SIZE : 8);
        if (blocks[i] == NULL) {
            goto fail;
        }
    }
    // The node and each present optional allocation belong to the real Wi-Fi allocator.
    // Stable public fields give identical input in independently booted images.
    for (unsigned i = 0; i < count; ++i) {
        uint8_t **parts = &blocks[i * BLOCKS_PER_NODE];
        uint8_t *node = parts[0];
        node_ids[i] = (uintptr_t)node;
        if (i + 1 < count) {
            memcpy(node, &parts[BLOCKS_PER_NODE], sizeof(node));
        }
        memcpy(node + OPTIONAL_FIRST, &parts[1], sizeof(node));
        memcpy(node + OPTIONAL_SECOND, &parts[2], sizeof(node));
        const uint8_t bssid[BSSID_BYTES] = {2, 0x43, 0x33, 0x50, 0x52, i + 1};
        memcpy(node + ENTRY_BSSID_OFFSET, bssid, sizeof(bssid));
        memcpy(node + 10, "pilot-1", 7);
        node[16] += i;
        node[42] = 7;
        node[43] = 1 + 5 * i;
        node[45] = (uint8_t)(-35 - 10 * (int)i);
        node[46] = i == 0 ? 3 : 7;
    }
    test_osi._mutex_lock(g_wifi_global_lock);
    uint8_t *head_slot = g_ic + QUEUE_HEAD_OFFSET;
    if (scannum != 0 || load_pointer(head_slot) != NULL || load_pointer(g_ic + QUEUE_TAIL) != head_slot) {
        test_osi._mutex_unlock(g_wifi_global_lock);
        goto fail;
    }
    if (count) {
        memcpy(head_slot, &blocks[0], sizeof(blocks[0]));
        memcpy(g_ic + QUEUE_TAIL, &blocks[(count - 1) * BLOCKS_PER_NODE], sizeof(blocks[0]));
        scannum = count;
    }
    for (unsigned i = 0; i < count * BLOCKS_PER_NODE; ++i) {
        atomic_store(&pending[i], (uintptr_t)blocks[i]);
    }
    atomic_store(&watching, true);
    test_osi._mutex_unlock(g_wifi_global_lock);
    return true;

fail:
    for (unsigned i = 0; i < count * BLOCKS_PER_NODE; ++i) {
        if (blocks[i] != NULL) {
            underlying_free(blocks[i]);
        }
    }
    puts("GETTER fixture setup failed");
    return false;
}

enum operation { GET, PUBLIC_NULL, INTERNAL_NULL, CLEAR, BULK };
struct step {
    const char *name;
    enum operation op;
    int seed;  // -1 continues with the queue left by the preceding call.
    int status, head, tail;
    unsigned count, freed_nodes;
};

static bool run_step(const struct step *step)
{
    wifi_ap_record_t records[2];
    memset(records, 0xa5, sizeof(records));
    esp_err_t status;
    uint16_t returned = 0;
    test_osi._mutex_lock(g_wifi_global_lock);
    observe_dequeue = (step->op == GET || step->op == INTERNAL_NULL) && step->status == ESP_OK;
    observed_before_decrement = 0;
    if (observe_dequeue) {
        const uint8_t *head = load_pointer(g_ic + QUEUE_HEAD_OFFSET);
        if (head == NULL) {
            test_osi._mutex_unlock(g_wifi_global_lock);
            return false;
        }
        expected_next = load_pointer(head);
        before_count = scannum;
    }
    test_osi._mutex_unlock(g_wifi_global_lock);
    switch (step->op) {
        case GET:
            status = esp_wifi_scan_get_ap_record(&records[0]);
            break;
        case PUBLIC_NULL:
            status = esp_wifi_scan_get_ap_record(NULL);
            break;
        case INTERNAL_NULL: {
            uint32_t request[6] = {0};
            status = wifi_get_ap_record_process(request);
            break;
        }
        case BULK:
            returned = 2;
            status = esp_wifi_scan_get_ap_records(&returned, records);
            break;
        default:
            status = esp_wifi_clear_ap_list();
            break;
    }

    test_osi._mutex_lock(g_wifi_global_lock);
    int head = node_id(load_pointer(g_ic + QUEUE_HEAD_OFFSET));
    const uint8_t *tail_slot = load_pointer(g_ic + QUEUE_TAIL);
    int tail = tail_slot == g_ic + QUEUE_HEAD_OFFSET ? 0 : tail_slot == NULL ? -1 : node_id(tail_slot);
    unsigned count = scannum;
    unsigned release_mask = freed;
    unsigned locked_mask = freed_under_lock;
    unsigned before_decrement = observed_before_decrement;
    unsigned expected_observations = observe_dequeue ? BLOCKS_PER_NODE : 0;
    observe_dequeue = false;
    test_osi._mutex_unlock(g_wifi_global_lock);
    printf("GETTER step=%s status=%d count=%u head=%d tail=%d freed=%03x locked=%03x "
           "before_decrement=%u bulk=%u record=",
           step->name, status, count, head, tail, release_mask, locked_mask, before_decrement, returned);
    const uint8_t *bytes = (const uint8_t *)records;
    size_t length = step->op == BULK ? sizeof(records) : step->op == GET ? sizeof(records[0]) : 0;
    for (unsigned i = 0; i < length; ++i) {
        printf("%02x", bytes[i]);
    }
    if (length == 0) {
        putchar('-');
    }
    putchar('\n');
    unsigned expected_mask = (1u << (step->freed_nodes * BLOCKS_PER_NODE)) - 1;
    return status == step->status && count == step->count && head == step->head && tail == step->tail &&
           release_mask == expected_mask && locked_mask == expected_mask &&
           before_decrement == expected_observations && (step->op != BULK || returned == 2);
}

#ifdef C3_FREE_BSS_PROBE
static bool check_free_bss(void)
{
    static const char *const expected_order[] = {"N", "AN", "BN", "ABN"};
#ifdef C3_REPLACE_FREE_BSS
    puts("FREE BSS image=source");
#else
    puts("FREE BSS image=retail");
#endif
    bool pass = true;
    for (unsigned mask = 0; mask < 4 && pass; ++mask) {
        if (!seed_queue(1, mask)) {
            pass = false;
            break;
        }
        test_osi._mutex_lock(g_wifi_global_lock);
        release_count = null_releases = 0;
        memset(release_order, 0, sizeof(release_order));
        atomic_store(&record_release_order, true);
        test_osi._mutex_unlock(g_wifi_global_lock);

        wifi_ap_record_t record;
        esp_err_t status = esp_wifi_scan_get_ap_record(&record);

        test_osi._mutex_lock(g_wifi_global_lock);
        atomic_store(&record_release_order, false);
        bool empty = scannum == 0 && load_pointer(g_ic + QUEUE_HEAD_OFFSET) == NULL &&
                     load_pointer(g_ic + QUEUE_TAIL) == g_ic + QUEUE_HEAD_OFFSET;
        unsigned locked = freed_under_lock;
        test_osi._mutex_unlock(g_wifi_global_lock);
        atomic_store(&watching, false);
        printf("FREE BSS mask=%u status=%d order=%s null_frees=%u locked=%x empty=%d\n",
               mask, status, release_order, null_releases, locked, empty);
        pass = status == ESP_OK && empty && locked == (1u | (mask << 1)) &&
               null_releases == 0 && strcmp(release_order, expected_order[mask]) == 0;
    }
    if (pass) {
        // This image filters the debug-level stock diagnostic at wifi_log.
        // Count every OS _free from this synchronous call, including _free(NULL).
        test_osi._mutex_lock(g_wifi_global_lock);
        null_case_frees = 0;
        atomic_store(&null_case_task, xTaskGetCurrentTaskHandle());
        free_bss_info(NULL);
        atomic_store(&null_case_task, NULL);
        test_osi._mutex_unlock(g_wifi_global_lock);
        printf("FREE BSS null_entry returned=1 frees=%u\n", null_case_frees);
        pass = null_case_frees == 0;
    }
    puts(pass ? "FREE BSS PASS" : "FREE BSS FAIL");
    return pass;
}
#endif

#ifdef C3_CLEAR_BSS_PROBE
static bool check_clear_bss(void)
{
#ifdef C3_REPLACE_CLEAR_BSS
    puts("CLEAR BSS image=source");
#else
    puts("CLEAR BSS image=retail");
#endif
    static const unsigned counts[] = {0, 1, 3};
    for (unsigned i = 0; i < sizeof(counts) / sizeof(counts[0]); ++i) {
        unsigned n = counts[i];
        if (!seed_queue(n, 0)) {
            return false;
        }
        clear_event_count = 0;
        atomic_store(&clear_task, xTaskGetCurrentTaskHandle());
        clear_bss_queue();
        atomic_store(&clear_task, NULL);
        atomic_store(&watching, false);
        printf("CLEAR BSS nodes=%u events=%u\n", n, clear_event_count);
        bool pass = clear_event_count == n + 2;
        for (unsigned j = 0; j < clear_event_count && j < MAX_NODES + 2; ++j) {
            struct clear_event e = clear_events[j];
            char op = j == 0 ? 'L' : j == n + 1 ? 'U' : (char)('0' + j);
            printf("CLEAR BSS op=%c head=%d tail=%d count=%u locked=%d\n",
                   e.op, e.head, e.tail, e.count, e.locked);
            pass &= e.op == op && e.head == (j < n ? (int)j + 1 : 0) &&
                    e.tail == (j < n ? (int)n : 0) && e.count == (op == 'U' ? 0 : n) && e.locked;
        }
        if (!pass) {
            puts("CLEAR BSS FAIL");
            return false;
        }
    }
    puts("CLEAR BSS PASS");
    return true;
}
#endif

bool scan_getter_probe_run(void)
{
    static const struct step cases[] = {
        // name, operation, seed, expected return, head, tail, count, released node groups
        {"empty",           GET,            0, ESP_FAIL,            0, 0, 0, 0},
        {"public-null",     PUBLIC_NULL,    1, ESP_ERR_INVALID_ARG, 1, 1, 1, 0},
        {"singleton",       GET,           -1, ESP_OK,              0, 0, 0, 1},
        {"empty-again",     GET,           -1, ESP_FAIL,            0, 0, 0, 1},
        {"first",           GET,            3, ESP_OK,              2, 3, 2, 1},
        {"second",          GET,           -1, ESP_OK,              3, 3, 1, 2},
        {"discard-last",    INTERNAL_NULL, -1, ESP_OK,              0, 0, 0, 3},
        {"before-clear",    GET,            3, ESP_OK,              2, 3, 2, 1},
        {"clear-remainder", CLEAR,         -1, ESP_OK,              0, 0, 0, 3},
        {"after-clear",     GET,           -1, ESP_FAIL,            0, 0, 0, 3},
        {"bulk-limited",    BULK,           3, ESP_OK,              0, 0, 0, 3},
    };
    bool ok = true;
    for (unsigned i = 0; ok && i < sizeof(cases) / sizeof(cases[0]); ++i) {
        const struct step *step = &cases[i];
        if (step->seed >= 0) {
            ok = seed_queue(step->seed, 3);
        }
        if (ok) {
            ok = run_step(step);
        }
    }
    atomic_store(&watching, false);
    puts(ok ? "GETTER PILOT PASS" : "GETTER PILOT FAIL");
#ifdef C3_FREE_BSS_PROBE
    if (ok) {
        ok = check_free_bss();
    }
#endif
#ifdef C3_CLEAR_BSS_PROBE
    if (ok) {
        ok = check_clear_bss();
    }
#endif
    return ok;
}
