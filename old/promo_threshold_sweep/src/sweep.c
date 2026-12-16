// file: sweep.c
// NOTE: this file would need to be copied to the src/ folder
//       of the THP repo; build.py would create the correct
//       build directory
// AI GENERATED SOURCE, USE WITH CARE

# define _POSIX_C_SOURCE 200809L

// link to THP evaluation driver
# include "evaluation/evaluation.h"

# include <errno.h>
# include <inttypes.h>
# include <linux/perf_event.h>
# include <stdio.h>
# include <stdlib.h>
# include <string.h>
# include <time.h>
# include <unistd.h>

// [CONFIGURATION] =======================
// Geometry comes from the THP module; all experiment choices arrive on argv.
# define SWEEP_SPARSE_PAGES 4
# define SWEEP_POLL_NS 1000000L
// [CONFIGURATION] ENDs ==================

// One process owns one sample; selected pages and counters live outside the arena
struct sweep_options
{
    const char * results;        // private output path supplied by the driver
    const char * workload;       // chase or matrix
    const char * pattern;        // population layout and order
    const char * timing;         // overlap or settled selective promotion
    const char * policy_name;    // validated string used in the result
    enum thp_policy_mode policy; // per-mapping policy
    size_t regions;              // number of 2 MiB regions
    size_t pages;                // populated pages per region for partial patterns
    size_t iterations;           // repeated steady work
    size_t wait_ms;              // equal observation delay across policies

    // sweep variables
    size_t density;              // zero disables this trigger
    size_t run;                  // zero disables this trigger
    size_t retries;              // extra EAGAIN attempts

    uint64_t seed;               // reproducible access order
};

// [INTERNAL API] ========================
static int _options(int argc, char * argv[], struct sweep_options * options);
static int _prepare(struct evaluation_context * context, const struct sweep_options * options);
static int _work(struct evaluation_context * context, const struct sweep_options * options);
static int _settle(struct evaluation_context * context);
static int _memory(struct thp_container * container, size_t * rss, size_t * huge);
static int _report(struct evaluation_context * context, const struct sweep_options * options,
                   const uint64_t times[7], const size_t memory[6], const int errors[3],
                   struct evaluation_counter counters[2], size_t pending);

// Parse explicit options without loading or modifying the submodule configuration.
static int _options(int argc, char * argv[], struct sweep_options * options)
{
    int index;
    unsigned long long value;
    char * end;

    *options = (struct sweep_options){ .policy = THP_POLICY_DISABLED };
    // Every option takes a value; reject missing values before looking at argv.
    for (index = 1; index < argc; index += 2)
    {
        if (index + 1 >= argc)
            return -1;
        if (strcmp(argv[index], "--results") == 0)
            options->results = argv[index + 1];
        else if (strcmp(argv[index], "--workload") == 0)
            options->workload = argv[index + 1];
        else if (strcmp(argv[index], "--pattern") == 0)
            options->pattern = argv[index + 1];
        else if (strcmp(argv[index], "--timing") == 0)
            options->timing = argv[index + 1];
        else if (strcmp(argv[index], "--policy") == 0)
            options->policy_name = argv[index + 1];
        else
        {
            // Reject signs, trailing text and values too large for a size counter.
            if (argv[index + 1][0] < '0' || argv[index + 1][0] > '9')
                return -1;
            errno = 0;
            value = strtoull(argv[index + 1], &end, 10);
            if (errno != 0 || *end != '\0' || value > SIZE_MAX)
                return -1;
            if (strcmp(argv[index], "--regions") == 0)
                options->regions = (size_t)value;
            else if (strcmp(argv[index], "--pages") == 0)
                options->pages = (size_t)value;
            else if (strcmp(argv[index], "--iterations") == 0)
                options->iterations = (size_t)value;
            else if (strcmp(argv[index], "--wait-ms") == 0)
                options->wait_ms = (size_t)value;
            else if (strcmp(argv[index], "--density") == 0)
                options->density = (size_t)value;
            else if (strcmp(argv[index], "--run") == 0)
                options->run = (size_t)value;
            else if (strcmp(argv[index], "--retries") == 0)
                options->retries = (size_t)value;
            else if (strcmp(argv[index], "--seed") == 0)
                options->seed = (uint64_t)value;
            else
                return -1;
        }
    }
    // Only fixed identifiers may be interpolated into the JSON result.
    if (options->results == NULL || options->workload == NULL || options->pattern == NULL ||
        options->timing == NULL || options->policy_name == NULL || options->regions == 0 ||
        options->iterations == 0 || options->pages == 0 || options->pages > THP_PAGES_PER_REGION ||
        options->regions > SIZE_MAX / THP_REGION_BYTES || options->wait_ms > 86400000 ||
        options->density > THP_PAGES_PER_REGION || options->run > THP_PAGES_PER_REGION)
        return -1;
    if (strcmp(options->workload, "chase") != 0 && strcmp(options->workload, "matrix") != 0)
        return -1;
    if (strcmp(options->timing, "overlap") != 0 && strcmp(options->timing, "settled") != 0)
        return -1;
    if (strcmp(options->pattern, "dense") != 0 && strcmp(options->pattern, "sparse") != 0 &&
        strcmp(options->pattern, "random") != 0 && strcmp(options->pattern, "phase") != 0 &&
        strcmp(options->pattern, "contiguous") != 0 && strcmp(options->pattern, "scattered") != 0)
        return -1;
    // Policy selection is isolated here; later lifecycle branches use the enum.
    if (strcmp(options->policy_name, "selective") == 0)
        options->policy = THP_POLICY_SELECTIVE;
    else if (strcmp(options->policy_name, "always") == 0)
        options->policy = THP_POLICY_ALWAYS;
    else if (strcmp(options->policy_name, "khugepaged") == 0)
        options->policy = THP_POLICY_KHUGEPAGED;
    else if (strcmp(options->policy_name, "disabled") != 0)
        return -1;
    if (options->policy == THP_POLICY_SELECTIVE && options->density == 0 && options->run == 0)
        return -1;
    THP_DENSITY_THRESHOLD_PAGES = options->density;
    THP_RUN_THRESHOLD_PAGES = options->run;
    THP_COLLAPSE_RETRIES = options->retries;
    return 0;
}

// Select the same pages for every policy; only random changes population order.
static int _prepare(struct evaluation_context * context, const struct sweep_options * options)
{
    size_t selected = THP_PAGES_PER_REGION;
    size_t index;
    size_t offset;
    size_t other;
    size_t temporary;

    // Partial patterns use either a prefix or evenly spaced pages in each region.
    if (strcmp(options->pattern, "sparse") == 0)
        selected = SWEEP_SPARSE_PAGES;
    else if (strcmp(options->pattern, "contiguous") == 0 || strcmp(options->pattern, "scattered") == 0)
        selected = options->pages;
    context->page_count = options->regions * selected;
    context->reuse_count = strcmp(options->pattern, "phase") == 0 ? SWEEP_SPARSE_PAGES : context->page_count;
    if (context->page_count > SIZE_MAX / sizeof(*context->pages) ||
        context->reuse_count > SIZE_MAX / options->iterations)
    {
        errno = EOVERFLOW;
        return -1;
    }
    context->pages = malloc(context->page_count * sizeof(*context->pages));
    if (context->pages == NULL)
        return -1;
    // Integer spacing gives unique pages even when the density does not divide 512.
    for (index = 0; index < context->page_count; ++index)
    {
        offset = index % selected;
        if (strcmp(options->pattern, "scattered") == 0 || strcmp(options->pattern, "sparse") == 0)
            offset = offset * THP_PAGES_PER_REGION / selected;
        context->pages[index] = index / selected * THP_PAGES_PER_REGION + offset;
    }
    // Fisher-Yates uses the shared deterministic generator and identical seeds.
    if (strcmp(options->pattern, "random") == 0)
        for (index = context->page_count; index > 1; --index)
        {
            other = (size_t)(evaluation_random(&context->random_state) % index);
            temporary = context->pages[index - 1];
            context->pages[index - 1] = context->pages[other];
            context->pages[other] = temporary;
        }
    return 0;
}

// Reuse a dependent pointer chain or compute matrix rows with a small shared vector.
static int _work(struct evaluation_context * context, const struct sweep_options * options)
{
    size_t iteration;
    size_t step;
    size_t column;
    size_t index = 0;
    size_t columns = THP_BASE_PAGE_BYTES / sizeof(double);
    double sum;
    const double * values;
    const double * vector = context->scratch;

    // Keep each workload's inner loop separate to avoid a per-access dispatch cost.
    if (strcmp(options->workload, "chase") == 0)
    {
        for (iteration = 0; iteration < options->iterations; ++iteration)
            for (step = 0; step < context->reuse_count; ++step)
            {
                index = *(const size_t * )evaluation_page(context, index);
                if (index >= context->reuse_count)
                    return -1;
                context->checksum += index;
            }
        if (index != 0)
            return -1;
    }
    else
        for (iteration = 0; iteration < options->iterations; ++iteration)
            for (step = 0; step < context->reuse_count; ++step)
            {
                values = (const double * )evaluation_page(context, step);
                sum = 0.0;
                for (column = 0; column < columns; ++column)
                    sum += values[column] * vector[column];
                if (sum < (double)columns - 0.01 || sum > (double)columns + 0.01)
                    return -1;
                context->checksum += (uint64_t)sum;
            }
    context->operations = context->reuse_count * options->iterations;
    return 0;
}

// ZEROPAGE wakes writers before metadata updates; wait for final events before stop.
static int _settle(struct evaluation_context * context)
{
    size_t index;
    size_t expected = context->page_count / context->container->region_count;
    struct thp_region * region;
    struct thp_handler_stats stats = { 0 };
    struct timespec delay = { .tv_sec = 0, .tv_nsec = SWEEP_POLL_NS };
    int ready;

    // The driver bounds the whole process lifetime; a stuck handler cannot hang a run.
    for (;;)
    {
        ready = 1;
        pthread_mutex_lock(&context->container->mutex);
        for (index = 0; index < context->container->region_count; ++index)
        {
            region = &context->container->regions[index];
            if ((region->state == THP_TRACKING && region->touched_count < expected) ||
                region->state == THP_UNREGISTERING)
                ready = 0;
        }
        pthread_mutex_unlock(&context->container->mutex);
        // Fatal tracking errors invalidate the entire sample.
        if (thp_handler_snapshot(context->handler, &stats) != 0 || stats.runtime_errno != 0)
        {
            errno = stats.runtime_errno != 0 ? stats.runtime_errno : EIO;
            return -1;
        }
        if (ready)
            return thp_handler_stop(context->handler);
        if (nanosleep(&delay, NULL) != 0 && errno != EINTR)
            return -1;
    }
}

// Attribute only complete VMAs to the arena; merged VMAs produce unavailable data.
static int _memory(struct thp_container * container, size_t * rss, size_t * huge)
{
    FILE * stream = fopen("/proc/self/smaps", "r");
    char line[512];
    unsigned long long start;
    unsigned long long end;
    size_t value;
    size_t covered = 0;
    uintptr_t base = (uintptr_t)container->base;
    int include = 0;
    int failed;

    *rss = 0;
    *huge = 0;
    if (stream == NULL)
        return errno;
    // Sum only arena VMAs, including slices split by per-region memory advice.
    while (fgets(line, sizeof(line), stream) != NULL)
    {
        if (sscanf(line, "%llx-%llx", &start, &end) == 2)
        {
            include = start >= base && end <= base + container->length;
            if (include)
                covered += (size_t)(end - start);
        }
        else if (include && sscanf(line, "Rss: %zu kB", &value) == 1)
            *rss += value;
        else if (include && sscanf(line, "AnonHugePages: %zu kB", &value) == 1)
            *huge += value;
    }
    failed = ferror(stream) || covered != container->length;
    fclose(stream);
    return failed ? ENODATA : 0;
}

// Results are separate from diagnostics; the driver validates exit status and JSON.
static int _report(struct evaluation_context * context, const struct sweep_options * options,
                   const uint64_t times[7], const size_t memory[6], const int errors[3],
                   struct evaluation_counter counters[2], size_t pending)
{
    FILE * stream;
    struct thp_handler_stats stats = { 0 };
    struct thp_region region = { 0 };
    size_t index;
    int failed = 0;

    if (context->handler != NULL && thp_handler_snapshot(context->handler, &stats) != 0)
        return -1;
    if (stats.runtime_errno != 0)
    {
        errno = stats.runtime_errno;
        return -1;
    }
    stream = fopen(options->results, "wx");
    if (stream == NULL)
        return -1;
    fprintf(stream, "{\"schema_version\":1,\"workload\":\"%s\",\"pattern\":\"%s\",\"timing\":\"%s\","
            "\"policy\":\"%s\",\"regions\":%zu,\"pages\":%zu,\"iterations\":%zu,\"seed\":%" PRIu64 ","
            "\"density\":%zu,\"run\":%zu,\"wait_ms\":%zu,\"retries\":%zu,"
            "\"base_page_bytes\":%zu,\"region_bytes\":%zu,\"populated_pages\":%zu,\"reused_pages\":%zu,",
            options->workload, options->pattern, options->timing, options->policy_name,
            options->regions, options->pages, options->iterations, options->seed, options->density,
            options->run, options->wait_ms, options->retries, THP_BASE_PAGE_BYTES, THP_REGION_BYTES,
            context->page_count, context->reuse_count);
    fprintf(stream, "\"setup_ns\":%" PRIu64 ",\"population_ns\":%" PRIu64 ",\"wait_ns\":%" PRIu64
            ",\"settle_ns\":%" PRIu64 ",\"steady_ns\":%" PRIu64 ",\"drain_ns\":%" PRIu64
            ",\"total_ns\":%" PRIu64 ",\"active_ns\":%" PRIu64 ",\"operations\":%zu,\"checksum\":%" PRIu64 ",",
            times[0], times[1], times[2], times[3], times[4], times[5], times[6],
            times[0] + times[1] + times[3] + times[4] + times[5], context->operations, context->checksum);
    // Memory errors remain explicit; zero must never mean an unavailable measurement.
    fprintf(stream, "\"memory\":[");
    for (index = 0; index < 3; ++index)
        fprintf(stream, "%s{\"phase\":\"%s\",\"rss_kib\":%zu,\"huge_kib\":%zu,\"errno\":%d}",
                index == 0 ? "" : ",", index == 0 ? "population" : index == 1 ? "before_steady" : "final",
                memory[2 * index], memory[2 * index + 1], errors[index]);
    fprintf(stream, "],\"perf\":[");
    for (index = 0; index < 2; ++index)
        fprintf(stream, "%s{\"event\":\"%s\",\"errno\":%d,\"raw\":%" PRIu64
                ",\"time_enabled\":%" PRIu64 ",\"time_running\":%" PRIu64 "}",
                index == 0 ? "" : ",", index == 0 ? "dtlb_reads" : "dtlb_read_misses",
                counters[index].error, counters[index].values[0], counters[index].values[1], counters[index].values[2]);
    fprintf(stream, "],\"pending_before_steady\":%zu,\"fault_events\":%zu,\"distinct_pages\":%zu,"
            "\"collapse_attempts\":%zu,\"collapse_failures\":%zu,\"collapse_ns\":%" PRIu64
            ",\"promoted_regions\":%zu,\"failed_regions\":%zu,\"runtime_errno\":%d,\"region_stats\":[",
            pending, stats.fault_events, stats.distinct_pages, stats.collapse_attempts,
            stats.collapse_failures, stats.collapse_ns, stats.promoted_regions, stats.failed_regions, stats.runtime_errno);
    // Region snapshots preserve trigger evidence and failure errno after registration ends.
    for (index = 0; context->handler != NULL && index < options->regions; ++index)
    {
        if (thp_container_region(context->container, index, &region) != 0)
        {
            failed = 1;
            break;
        }
        fprintf(stream, "%s{\"index\":%zu,\"touched_count\":%zu,\"max_contiguous_run\":%zu,"
                "\"state\":%d,\"collapse_errno\":%d}", index == 0 ? "" : ",", index,
                region.touched_count, region.max_contiguous_run, region.state, region.collapse_errno);
        thp_container_region_destroy(&region);
    }
    fprintf(stream, "],\"complete\":%s}\n", failed ? "false" : "true");
    failed |= ferror(stream) != 0;
    failed |= fclose(stream) != 0;
    if (failed)
        errno = EIO;
    return failed ? -1 : 0;
}
// [INTERNAL API] ENDS ===================

// A fresh executable instance performs exactly one sample and never alters host settings.
int main(int argc, char * argv[])
{
    struct sweep_options options;
    struct evaluation_context context = { 0 };
    struct evaluation_counter counters[2] = { { .fd = -1 }, { .fd = -1 } };
    struct timespec delay;
    uint64_t times[7] = { 0 }; // setup, population, wait, settle, steady, drain, total
    size_t memory[6] = { 0 }; // RSS and huge KiB at three phase boundaries
    int errors[3] = { 0 }; // availability of each arena memory observation
    size_t index;
    size_t column;
    size_t columns = THP_BASE_PAGE_BYTES / sizeof(double);
    size_t pending = 0;
    size_t expected;
    double * vector;
    double * values;
    uint64_t start;
    uint64_t stamp;
    int failure = 0;

    if (_options(argc, argv, &options) != 0)
    {
        commons_log("sweep", LOG_LEVEL_ERROR, "Invalid or missing sample arguments");
        return EXIT_FAILURE;
    }
    context.random_state = options.seed;
    start = evaluation_now();
    // Create the mapping and selective service before any user-space page touch.
    if (thp_container_create(&context.container, options.regions, options.policy) != 0)
        goto failed;
    if (options.policy == THP_POLICY_SELECTIVE && thp_handler_start(&context.handler, context.container) != 0)
        goto failed;
    if (_prepare(&context, &options) != 0)
        goto failed;
    vector = malloc(columns * sizeof(*vector));
    context.scratch = vector;
    if (vector == NULL)
        goto failed;
    for (column = 0; column < columns; ++column)
        vector[column] = 1.0 / (double)(column + 1);
    times[0] = evaluation_now() - start;
    stamp = evaluation_now();
    // Writes ensure real base-page allocation instead of reads from the shared zero page.
    for (index = 0; index < context.page_count; ++index)
    {
        if (strcmp(options.workload, "chase") == 0)
            *(size_t * )evaluation_page(&context, index) = (index + 1) % context.reuse_count;
        else
        {
            values = (double * )evaluation_page(&context, index);
            for (column = 0; column < columns; ++column)
                values[column] = (double)(column + 1);
        }
    }
    times[1] = evaluation_now() - stamp;
    errors[0] = _memory(context.container, &memory[0], &memory[1]);
    stamp = evaluation_now();
    // khugepaged only becomes eligible after initial base-page population.
    if (options.policy == THP_POLICY_KHUGEPAGED && thp_container_enable_khugepaged(context.container) != 0)
        goto failed;
    delay.tv_sec = (time_t)(options.wait_ms / 1000);
    delay.tv_nsec = (long)(options.wait_ms % 1000) * 1000000L;
    while (nanosleep(&delay, &delay) != 0)
        if (errno != EINTR)
            goto failed;
    times[2] = evaluation_now() - stamp;
    stamp = evaluation_now();
    // Settled mode drains only the selective service; it cannot promise khugepaged completion.
    if (context.handler != NULL && strcmp(options.timing, "settled") == 0 && _settle(&context) != 0)
        goto failed;
    times[3] = evaluation_now() - stamp;
    errors[1] = _memory(context.container, &memory[2], &memory[3]);
    // Record outstanding promotion or fault accounting before steady measurements.
    if (context.handler != NULL && strcmp(options.timing, "overlap") == 0)
    {
        expected = context.page_count / options.regions;
        pthread_mutex_lock(&context.container->mutex);
        for (index = 0; index < options.regions; ++index)
            if (context.container->regions[index].state == THP_UNREGISTERING ||
                context.container->regions[index].state == THP_QUEUED_FOR_COLLAPSE ||
                context.container->regions[index].state == THP_COLLAPSING ||
                (context.container->regions[index].state == THP_TRACKING &&
                 context.container->regions[index].touched_count < expected))
                ++pending;
        pthread_mutex_unlock(&context.container->mutex);
    }
    for (index = 0; index < 2; ++index)
    {
        evaluation_counter_open(&counters[index], index == 0 ? PERF_COUNT_HW_CACHE_RESULT_ACCESS : PERF_COUNT_HW_CACHE_RESULT_MISS);
        evaluation_counter_start(&counters[index]);
    }
    stamp = evaluation_now();
    if (_work(&context, &options) != 0)
    {
        errno = EILSEQ;
        goto failed;
    }
    times[4] = evaluation_now() - stamp;
    for (index = 0; index < 2; ++index)
        evaluation_counter_stop(&counters[index]);
    stamp = evaluation_now();
    // Drain after reuse in overlap mode, preserving its cost separately.
    if (context.handler != NULL && _settle(&context) != 0)
        goto failed;
    times[5] = evaluation_now() - stamp;
    times[6] = evaluation_now() - start;
    errors[2] = _memory(context.container, &memory[4], &memory[5]);
    if (_report(&context, &options, times, memory, errors, counters, pending) != 0)
        goto failed;
    goto cleanup;

failed:
    failure = errno != 0 ? errno : EIO;
cleanup:
    // Cleanup is also used after partial startup; do not unmap a live handler's arena.
    for (index = 0; index < 2; ++index)
        if (counters[index].fd >= 0)
            evaluation_counter_stop(&counters[index]);
    free(context.scratch);
    free(context.pages);
    if (thp_handler_destroy(&context.handler) != 0 && failure == 0)
        failure = errno;
    if (context.handler == NULL && thp_container_destroy(context.container) != 0 && failure == 0)
        failure = errno;
    commons_log("sweep", failure == 0 ? LOG_LEVEL_OK : LOG_LEVEL_ERROR,
                failure == 0 ? "Sample complete" : strerror(failure));
    return failure == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
