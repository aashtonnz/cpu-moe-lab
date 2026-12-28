#pragma once
// CPU-only, single-sequence greedy decoding using the public llama.cpp API.
#include "llama.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstring>
#include <iostream>
#include <iomanip>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#ifndef _WIN32
#include <sys/resource.h>
#endif

using Tokens = std::vector<llama_token>;
using Clock = std::chrono::steady_clock;

inline double ms(Clock::time_point start) {
    return std::chrono::duration<double, std::milli>(Clock::now() - start).count();
}

inline long peak_kib() {
#ifndef _WIN32
    rusage usage{};
    if (!getrusage(RUSAGE_SELF, &usage)) {
#ifdef __APPLE__
        return usage.ru_maxrss / 1024;
#else
        return usage.ru_maxrss;
#endif
    }
#endif
    return -1;
}

struct Model {
    std::unique_ptr<llama_model, decltype(&llama_model_free)> model{nullptr, llama_model_free};
    std::unique_ptr<llama_context, decltype(&llama_free)> ctx{nullptr, llama_free};
    const llama_vocab * vocab;
    int size;
    Tokens stops;

    Model(const char * path, int threads) {
        auto m = llama_model_default_params();
        m.n_gpu_layers = 0;
        model.reset(llama_model_load_from_file(path, m));
        if (!model) throw std::runtime_error(std::string("Cannot load ") + path);
        vocab = llama_model_get_vocab(model.get());
        size = llama_vocab_n_tokens(vocab);
        for (int i = 0; i < size; ++i)
            if (llama_vocab_is_eog(vocab, i)) stops.push_back(i);
        auto p = llama_context_default_params();
        p.n_ctx = 2048;
        p.n_batch = p.n_ubatch = 256;
        p.n_threads = p.n_threads_batch = threads;
        p.offload_kqv = p.op_offload = false;
        ctx.reset(llama_init_from_model(model.get(), p));
        if (!ctx) throw std::runtime_error("Cannot create context");
    }

    Tokens tokenize(const std::string & text) const {
        Tokens result(256);
        int n = llama_tokenize(vocab, text.data(), int(text.size()), result.data(), 256, false, true);
        if (n < 1) throw std::runtime_error("Invalid prompt or prompt exceeds 256 tokens");
        result.resize(n);
        return result;
    }

    llama_memory_t memory() const { return llama_get_memory(ctx.get()); }

    void decode(llama_token * data, int n, bool all = false) {
        auto batch = llama_batch_get_one(data, n);
        int8_t flags[5] = {1, 1, 1, 1, 1};
        if (all) {
            if (n > 5) throw std::runtime_error("Verification batch too large");
            batch.logits = flags;
        }
        if (llama_decode(ctx.get(), batch) != 0) throw std::runtime_error("llama_decode failed");
        llama_synchronize(ctx.get());
    }

    llama_token greedy(int row = -1) {
        float * logits = llama_get_logits_ith(ctx.get(), row);
        if (!logits) throw std::runtime_error("No logits for position");
        // Fixed-length workload. Apply the same end-of-generation mask in all arms.
        for (int id : stops) logits[id] = -INFINITY;
        auto best = std::max_element(logits, logits + size);
        if (!std::isfinite(*best)) throw std::runtime_error("Invalid logits");
        return int(best - logits);
    }

    void trim(int keep) {
        if (!llama_memory_seq_rm(memory(), 0, keep, -1))
            throw std::runtime_error("KV rollback failed");
    }
};
