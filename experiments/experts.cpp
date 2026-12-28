// Use llama.cpp's GGUF metadata override in memory. Leave the baseline and model file alone.
#include "../bench/model.hpp"
#include "ggml-cpu-impl.h"
#include "ggml-backend.h"
#include <map>
#include <sstream>
#include <cstdlib>

static int active = 8;
static int projections;
static uint64_t expert_bytes, shared_bytes;

extern "C" llama_model * __real_llama_model_load_from_file(const char *, llama_model_params);
extern "C" llama_model * __wrap_llama_model_load_from_file(const char *path, llama_model_params params) {
    llama_model_kv_override overrides[2]{};
    if (active != 8) {
        std::strcpy(overrides[0].key, "qwen3moe.expert_used_count");
        overrides[0].tag = LLAMA_KV_OVERRIDE_TYPE_INT;
        overrides[0].val_i64 = active;
        params.kv_overrides = overrides;
    }
    return __real_llama_model_load_from_file(path, params);
}

// Check every routed multiplication. Count weight operands on single-token steps.
extern "C" bool __real_ggml_cpu_extra_compute_forward(ggml_compute_params *, ggml_tensor *);
extern "C" bool __wrap_ggml_cpu_extra_compute_forward(ggml_compute_params *p, ggml_tensor *op) {
    if (p->ith == 0) {
        if (op->op == GGML_OP_MUL_MAT_ID) {
            const auto *weights = op->src[0], *ids = op->src[2];
            if (ids->ne[0] != active || weights->ne[2] != 128) {
                std::cerr << "Expert override failed, observed " << ids->ne[0] << '\n';
                std::abort();
            }
            ++projections;
            expert_bytes += ggml_nbytes(weights) / 128 * active;
        } else {
            for (auto *w : op->src) {
                if (!w || !w->buffer || ggml_backend_buffer_get_usage(w->buffer) != GGML_BACKEND_BUFFER_USAGE_WEIGHTS)
                    continue;
                shared_bytes += ggml_nbytes(w) / (op->op == GGML_OP_GET_ROWS ? w->ne[1] : 1);
            }
        }
    }
    return __real_ggml_cpu_extra_compute_forward(p, op);
}

static void step(Model &m, llama_token token) {
    projections = 0;
    expert_bytes = shared_bytes = 0;
    m.decode(&token, 1);
    if (projections != 144 || shared_bytes != 819182448 || expert_bytes != 92012544ULL * active)
        throw std::runtime_error("Unexpected weight use");
}

int main(int argc, char **argv) try {
    if (argc != 2) throw std::runtime_error("Usage: experts model.gguf");
    llama_log_set([](ggml_log_level level, const char *text, void *) {
        if (level == GGML_LOG_LEVEL_ERROR) std::cerr << text;
    }, nullptr);
    llama_backend_init();
    std::map<int, std::unique_ptr<Model>> models;
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream input(line);
        int limit;
        if (!(input >> active >> limit) || (active != 8 && active != 6 && active != 4)
            || limit < 2 || limit > 128) throw std::runtime_error("Bad trial");
        std::string prompt;
        if (!std::getline(input >> std::ws, prompt, '\t')) throw std::runtime_error("Missing prompt");
        Tokens replay;
        for (int id; input >> id;) replay.push_back(id);
        bool fixed = !replay.empty();
        if (fixed && int(replay.size()) != limit-1) throw std::runtime_error("Invalid replay");
        if (!models.count(active)) models[active] = std::make_unique<Model>(argv[1], 4);
        Model &m = *models.at(active);
        if (!fixed) prompt = "<|im_start|>user\n" + prompt + "<|im_end|>\n<|im_start|>assistant\n";
        for (auto id : replay) if (id < 0 || id >= m.size) throw std::runtime_error("Out of range");
        auto q = m.tokenize(prompt);
        Tokens out;
        out.reserve(limit);
        llama_memory_clear(m.memory(), false);
        auto choose = [&]() {
            if (fixed) return m.greedy();
            float *logits = llama_get_logits_ith(m.ctx.get(), -1);
            if (!logits) throw std::runtime_error("No logits");
            return int(std::max_element(logits, logits+m.size) - logits);
        };
        auto start = Clock::now();
        m.decode(q.data(), int(q.size()));
        auto token = choose();
        double first = ms(start);
        start = Clock::now();
        bool stopped = false;
        while (true) {
            if (!fixed && llama_vocab_is_eog(m.vocab, token)) { stopped = true; break; }
            out.push_back(token);
            if (int(out.size()) == limit) break;
            step(m, fixed ? replay[out.size()-1] : token);
            token = choose();
        }
        double decode = ms(start);
        std::cout << std::setprecision(10) << active << '\t' << first << '\t' << decode << '\t'
                  << (fixed ? "replay" : stopped ? "eog" : "limit") << '\t'
                  << (fixed ? expert_bytes : 0) << '\t' << (fixed ? shared_bytes : 0) << '\t';
        for (int id : out) std::cout << id << ' ';
        std::cout << '\t';
        if (!fixed && !out.empty()) {
            std::vector<char> text(65536);
            int n = llama_detokenize(m.vocab, out.data(), int(out.size()), text.data(), int(text.size()), false, true);
            if (n < 0) throw std::runtime_error("Response too long");
            for (int i=0; i<n; ++i)
                std::cout << std::hex << std::setw(2) << std::setfill('0') << int((unsigned char) text[i]);
            std::cout << std::dec;
        }
        std::cout << std::endl;
    }
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
