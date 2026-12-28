#include "model.hpp"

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
