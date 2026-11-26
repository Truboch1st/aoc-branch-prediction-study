// bench.cpp (v2)
// Measures a conditional-sum loop on sorted vs unsorted data.
//
// Usage:  bench <label> [rounds] [cpu]
//   label  - text copied into every CSV row (e.g. gcc_O2)
//   rounds - number of timed repetitions per configuration (default 30)
//   cpu    - logical CPU index to pin the thread to on Windows (default 2)
//
// Output: CSV on stdout, one row per timed measurement.

#include <algorithm>
#include <chrono>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#endif

// Prevents the compiler from inlining the function. Then it cannot
// merge repeated calls into one.
#if defined(_MSC_VER)
#define NOINLINE __declspec(noinline)
#else
#define NOINLINE __attribute__((noinline))
#endif

// The loop under study. The "if" is the branch.
NOINLINE long long conditional_sum(const int* data, std::size_t n, int threshold) {
    long long sum = 0;
    for (std::size_t i = 0; i < n; ++i) {
        if (data[i] >= threshold) {
            sum += data[i];
        }
    }
    return sum;
}

// Read through "volatile" before every call, so the compiler cannot
// assume the threshold is the same and hoist the work out of the loop.
static volatile int g_threshold = 0;

struct Config {
    int order;      // 0 = unsorted, 1 = sorted
    int prob_idx;   // index into PROBS
    int size_idx;   // index into SIZES
};

// Array sizes in elements (int = 4 bytes): 32 KB, 512 KB, 8 MB, 64 MB.
static const std::size_t SIZES[] = {8192, 131072, 2097152, 16777216};
// Percentage of elements that pass the condition (values are 0..99).
static const int PROBS[] = {0, 10, 50, 90, 100};
static const char* ORDER_NAMES[] = {"unsorted", "sorted"};

// Each timed run processes about the same number of elements in total,
// so that even the small arrays take long enough to time reliably.
static const std::size_t TOTAL_ELEMENTS = std::size_t(1) << 24;

// Runs one measurement. Returns time in milliseconds.
static double run_once(const int* data, std::size_t n, int threshold,
                       std::size_t passes, long long& total) {
    total = 0;
    g_threshold = threshold;
    auto start = std::chrono::steady_clock::now();
    for (std::size_t p = 0; p < passes; ++p) {
        int t = g_threshold;
        total += conditional_sum(data, n, t);
    }
    auto end = std::chrono::steady_clock::now();
    std::chrono::duration<double, std::milli> ms = end - start;
    return ms.count();
}

int main(int argc, char** argv) {
    const char* label = (argc > 1) ? argv[1] : "unlabeled";
    const int rounds = (argc > 2) ? std::atoi(argv[2]) : 30;
    const int cpu = (argc > 3) ? std::atoi(argv[3]) : 2;

#ifdef _WIN32
    SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS);
    if (SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu) == 0) {
        std::fprintf(stderr, "warning: could not pin thread to CPU %d\n", cpu);
    }
#else
    (void)cpu;
#endif

    const int n_sizes = sizeof(SIZES) / sizeof(SIZES[0]);
    const int n_probs = sizeof(PROBS) / sizeof(PROBS[0]);

    // Data: fixed seed, values uniform in 0..99. Threshold (100 - p)
    // makes about p percent of the elements pass the condition.
    std::mt19937 gen(12345);
    std::uniform_int_distribution<int> dist(0, 99);

    std::vector<std::vector<int>> unsorted(n_sizes), sorted(n_sizes);
    for (int s = 0; s < n_sizes; ++s) {
        unsorted[s].resize(SIZES[s]);
        for (auto& x : unsorted[s]) x = dist(gen);
        sorted[s] = unsorted[s];
        std::sort(sorted[s].begin(), sorted[s].end());   // not timed
    }

    // Reference checksums (not timed). Sorted and unsorted must agree.
    std::vector<std::vector<long long>> ref(n_sizes, std::vector<long long>(n_probs));
    for (int s = 0; s < n_sizes; ++s) {
        for (int p = 0; p < n_probs; ++p) {
            int thr = 100 - PROBS[p];
            long long a = conditional_sum(unsorted[s].data(), SIZES[s], thr);
            long long b = conditional_sum(sorted[s].data(), SIZES[s], thr);
            if (a != b) {
                std::fprintf(stderr, "checksum mismatch between sorted and unsorted\n");
                return 1;
            }
            ref[s][p] = a;
        }
    }

    // All configurations.
    std::vector<Config> configs;
    for (int s = 0; s < n_sizes; ++s)
        for (int p = 0; p < n_probs; ++p)
            for (int o = 0; o < 2; ++o)
                configs.push_back({o, p, s});

    std::mt19937 order_gen(2026);    // separate fixed seed for the run order

    std::printf("label,round,order,prob_pct,n_elements,passes,ms,ns_per_element,checksum\n");

    // Round -1 is a warm-up and is not printed.
    for (int round = -1; round < rounds; ++round) {
        // New random order every round, so that slow drift (heat, background
        // activity) is spread over all configurations.
        std::shuffle(configs.begin(), configs.end(), order_gen);

        for (const Config& c : configs) {
            const std::size_t n = SIZES[c.size_idx];
            const int prob = PROBS[c.prob_idx];
            const int thr = 100 - prob;
            const std::size_t passes = std::max<std::size_t>(1, TOTAL_ELEMENTS / n);
            const int* data = (c.order == 0) ? unsorted[c.size_idx].data()
                                             : sorted[c.size_idx].data();

            long long total = 0;
            double ms = run_once(data, n, thr, passes, total);

            if (total != ref[c.size_idx][c.prob_idx] * (long long)passes) {
                std::fprintf(stderr, "checksum mismatch in timed run\n");
                return 1;
            }
            if (round < 0) continue;     // warm-up round

            double ns_per_elem = ms * 1e6 / ((double)passes * (double)n);
            std::printf("%s,%d,%s,%d,%zu,%zu,%.4f,%.4f,%lld\n",
                        label, round, ORDER_NAMES[c.order], prob, n, passes,
                        ms, ns_per_elem, total);
        }
    }
    return 0;
}
