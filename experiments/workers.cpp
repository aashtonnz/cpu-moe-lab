// CPU worker comparison using the same target, prompt boundaries and sampler.
#include "../bench/model.hpp"
#include "ggml-cpu.h"

int main(int argc, char **argv) try {
    if (argc != 5) throw std::runtime_error("Usage: workers model threads tokens prompt");
    int threads = std::stoi(argv[2]), length = std::stoi(argv[3]);
    if (threads < 1 || threads > 256 || length < 2 || length > 1792)
        throw std::runtime_error("Invalid settings");
    llama_log_set([](ggml_log_level level, const char *text, void *) {
        if (level == GGML_LOG_LEVEL_ERROR) std::cerr << text;
    }, nullptr);
    llama_backend_init();
    std::unique_ptr<ggml_threadpool, decltype(&ggml_threadpool_free)> pool{nullptr, ggml_threadpool_free};
    Model target(argv[1], threads);
#ifdef REUSE_POOL
    auto params = ggml_threadpool_params_default(threads);
    pool.reset(ggml_threadpool_new(&params));
    if (!pool) throw std::runtime_error("Cannot create worker pool");
    llama_attach_threadpool(target.ctx.get(), pool.get(), nullptr);
#endif
    auto warmup = target.tokenize("Name a planet.");
    target.decode(warmup.data(), int(warmup.size()));
    for (int i = 0; i < 3; ++i) {
        auto id = target.greedy();
        target.decode(&id, 1);
    }
    llama_memory_clear(target.memory(), false);
    auto prompt = target.tokenize(argv[4]);
    Tokens out;
    out.reserve(length);
    auto start = Clock::now();
    target.decode(prompt.data(), int(prompt.size()));
    out.push_back(target.greedy());
    const double first = ms(start);
    start = Clock::now();
    while (int(out.size()) < length) {
        target.decode(&out.back(), 1);
        out.push_back(target.greedy());
    }
    const double decode = ms(start);
    std::cout << std::setprecision(10) << first << ',' << decode << ',';
    for (int id : out) std::cout << id << ' ';
    std::cout << '\n';
    if (pool) llama_detach_threadpool(target.ctx.get());
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
