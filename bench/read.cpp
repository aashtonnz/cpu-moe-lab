// Indicative sequential read rate. Excludes initialisation and includes thread startup.
#include <chrono>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <string>
#include <thread>
#include <vector>

int main(int argc, char ** argv) {
    if (argc != 2) return 1;
    const int workers = std::stoi(argv[1]);
    if (workers < 1 || workers > 256) return 1;
    const size_t count = 64ULL * 1024 * 1024;
    std::vector<uint64_t> data(count), sums(workers);
    std::iota(data.begin(), data.end(), uint64_t{1});
    for (int iteration = 0; iteration < 8; ++iteration) {
        std::vector<std::thread> pool;
        auto start = std::chrono::steady_clock::now();
        for (int i = 0; i < workers; ++i) {
            pool.emplace_back([&, i] {
                const auto begin = data.cbegin() + count * i / workers;
                const auto end = data.cbegin() + count * (i + 1) / workers;
                sums[i] = std::accumulate(begin, end, uint64_t{0});
            });
        }
        for (auto & worker : pool) worker.join();
        const double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
        const auto sum = std::accumulate(sums.begin(), sums.end(), uint64_t{0});
        if (sum != uint64_t(count) * (count + 1) / 2) return 2;
        if (iteration > 0) std::cout << count * sizeof(uint64_t) / seconds / 1e9 << '\n';
    }
}
