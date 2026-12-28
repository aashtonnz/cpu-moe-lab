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

double ms(Clock::time_point start) {
    return std::chrono::duration<double, std::milli>(Clock::now() - start).count();
}

long peak_kib() {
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

struct Trial {
    double prefill = 0, draft = 0, verify = 0, elapsed = 0;
    int passes = 0, proposed = 0, accepted = 0;
    Tokens output;
};

Trial run(Model & target, Model & draft, Tokens prompt, int k, int length) {
    Trial t;
    llama_memory_clear(target.memory(), false);
    llama_memory_clear(draft.memory(), false);
    auto start = Clock::now();
    target.decode(prompt.data(), int(prompt.size()));
    t.output.push_back(target.greedy());
    if (k) draft.decode(prompt.data(), int(prompt.size()));
    t.prefill = ms(start);

    start = Clock::now();
    while (int(t.output.size()) < length) {
        // The last emitted token has not been fed through the target yet.
        const int pos = int(prompt.size() + t.output.size()) - 1;
        const int width = std::min(k, length - int(t.output.size()) - 1);
        Tokens batch{t.output.back()};
        if (width) {
            auto before = Clock::now();
            // After full acceptance the draft cache lacks the last proposal.
            // Feed it with the new bonus token in a single call.
            int lag = pos - 1 - llama_memory_seq_pos_max(draft.memory(), 0);
            if (lag < 0 || lag > 1 || lag >= int(t.output.size()))
                throw std::runtime_error("Draft cache out of sync");
            draft.decode(&t.output.back() - lag, lag + 1);
            batch.push_back(draft.greedy());
            for (int j = 1; j < width; ++j) {
                draft.decode(&batch.back(), 1);
                batch.push_back(draft.greedy());
            }
            t.draft += ms(before);
        }
        auto before = Clock::now();
        target.decode(batch.data(), int(batch.size()), true);
        int accepted = 0;
        for (int j = 0; j <= width; ++j) {
            llama_token token = target.greedy(j);
            t.output.push_back(token);
            if (j == width || token != batch[j+1]) break;
            ++accepted;
        }
        if (accepted < width) {
            target.trim(pos + accepted + 1);
            draft.trim(pos + accepted + 1);
        }
        t.verify += ms(before);
        ++t.passes;
        t.proposed += width;
        t.accepted += accepted;
    }
    t.elapsed = ms(start);
    return t;
}

int main(int argc, char ** argv) try {
    if (argc != 6) throw std::runtime_error("Usage: cpu-moe target.gguf draft.gguf threads tokens repeats");
    int threads = std::stoi(argv[3]), length = std::stoi(argv[4]), repeats = std::stoi(argv[5]);
    if (threads < 1 || length < 8 || length > 1792 || repeats < 1)
        throw std::runtime_error("Invalid benchmark settings");
    llama_log_set([](ggml_log_level level, const char * text, void *) {
        if (level == GGML_LOG_LEVEL_ERROR) std::cerr << text;
    }, nullptr);

    llama_backend_init();
    Model target(argv[1], threads), draft(argv[2], threads);
    if (target.size != draft.size) throw std::runtime_error("Vocabulary sizes differ");
    for (int i = 0; i < target.size; ++i)
        if (std::strcmp(llama_vocab_get_text(target.vocab, i), llama_vocab_get_text(draft.vocab, i)))
            throw std::runtime_error("Different token at ID " + std::to_string(i));

    const char * domains[] = {"code", "reasoning", "prose"};
    const char * prompts[] = {
        "Write a Python binary search function on a sorted list returning the index or -1, with docstring and edge cases.",
        "A train travels 120 km at 60 km/h and returns the same 120 km at 40 km/h. Derive the average speed step by step.",
        "Write a vivid opening paragraph about an observatory perched above a quiet winter coastline before dawn."
    };
    const int widths[] = {0, 2, 4};
    std::cout << std::setprecision(10) << "repeat,domain,k,prompt_tokens,prefill_ms,decode_ms,draft_ms,verify_ms,passes,proposed,accepted,peak_kib,token_ids\n";
    for (int round = -1; round < repeats; ++round) {
        for (int d = 0; d < 3; ++d) {
            auto ids = target.tokenize(prompts[d]);
            if (ids != draft.tokenize(prompts[d])) throw std::runtime_error("Prompt tokenization differs");
            for (int j = 0; j < 3; ++j) {
                int k = widths[(j + d + round + 3) % 3];
                auto trial = run(target, draft, ids, k, round < 0 ? std::min(12, length) : length);
                std::cerr << (round < 0 ? "warmup" : std::to_string(round+1)) << " "
                          << domains[d] << " k=" << k << " " << trial.elapsed << " ms\n";
                if (round < 0) continue;
                std::cout << round+1 << ',' << domains[d] << ',' << k << ',' << ids.size()
                          << ',' << trial.prefill << ',' << trial.elapsed << ',' << trial.draft
                          << ',' << trial.verify << ',' << trial.passes << ',' << trial.proposed
                          << ',' << trial.accepted << ',' << peak_kib() << ',';
                for (int id : trial.output) std::cout << id << ' ';
                std::cout << std::endl;
            }
        }
    }
    return 0;
} catch (const std::exception & e) {
    std::cerr << e.what() << '\n';
    return 1;
}
