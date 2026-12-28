// Compare a single prompt batch, a two-part prompt and reuse of its first part.
#include "model.hpp"
#include <array>

struct Request {
    const char * domain;
    Tokens ids;
};

struct Session {
    Model & model;
    Tokens saved;

    int prepare(Tokens & input, int split, bool reuse) {
        if (split < 0 || split >= int(input.size()))
            throw std::runtime_error("Need a nonempty question");
        const bool hit = reuse && split > 0 && int(saved.size()) == split &&
                         std::equal(saved.begin(), saved.end(), input.begin());
        if (hit) {
            // Discard the last question and all its generated tokens.
            model.trim(split);
            if (llama_memory_seq_pos_max(model.memory(), 0) != split - 1)
                throw std::runtime_error("Unexpected retained context");
        } else {
            saved.clear();
            llama_memory_clear(model.memory(), false);
            if (split) model.decode(input.data(), split);
            if (reuse) saved.assign(input.begin(), input.begin() + split);
        }
        model.decode(input.data() + split, int(input.size()) - split);
        return hit ? split : 0;
    }
};

int main(int argc, char ** argv) try {
    if (argc != 5) throw std::runtime_error("Usage: cpu-prefix target.gguf threads tokens repeats");
    const int threads = std::stoi(argv[2]), length = std::stoi(argv[3]), repeats = std::stoi(argv[4]);
    if (threads < 1 || length < 2 || length > 1792 || repeats < 1)
        throw std::runtime_error("Invalid settings");
    llama_log_set([](ggml_log_level level, const char * text, void *) {
        if (level == GGML_LOG_LEVEL_ERROR) std::cerr << text;
    }, nullptr);
    llama_backend_init();
    Model model(argv[1], threads);
    const std::string instructions =
        "You are helping a reader learn a new subject. Answer the question directly, "
        "then give a clear explanation. Use everyday language. Define any technical terms "
        "you need. Check your reasoning and keep the answer focused on the request.\n\nQuestion:";
    const auto prefix = model.tokenize(instructions);
    auto request = [&](const char * domain, const char * question) {
        auto input = model.tokenize(instructions + " " + question);
        if (input.size() <= prefix.size() || !std::equal(prefix.begin(), prefix.end(), input.begin()))
            throw std::runtime_error("Tokenization changed at the boundary");
        return Request{domain, input};
    };
    std::array<Request, 3> requests = {{
        request("code", "Write a Python binary search function on a sorted list returning the index or -1, with docstring and edge cases."),
        request("reasoning", "A train travels 120 km at 60 km/h and returns the same 120 km at 40 km/h. Derive the average speed step by step."),
        request("prose", "Write a vivid opening paragraph about an observatory perched above a quiet winter coastline before dawn.")
    }};
    const char * modes[] = {"whole", "split", "reuse"};
    std::cout << std::setprecision(10)
              << "repeat,mode,position,domain,prompt_tokens,prefix_tokens,reused_tokens,first_ms,decode_ms,token_ids\n";
    // Rotate session order and which question pays the initial cost.
    for (int rep = -1; rep < repeats; ++rep) {
        for (int order = 0; order < 3; ++order) {
            const int mode = (order + std::max(rep, 0)) % 3;
            Session session{model, {}};
            for (int pos = 0; pos < 3; ++pos) {
                if (rep < 0 && (mode != 2 || pos == 2)) continue;
                auto & q = requests[(pos + std::max(rep, 0)) % 3];
                Tokens out;
                out.reserve(length);
                const auto start = Clock::now();
                int used = session.prepare(q.ids, mode == 0 ? 0 : int(prefix.size()), mode == 2);
                out.push_back(model.greedy());
                const auto first = ms(start);
                const auto next = Clock::now();
                while (int(out.size()) < (rep < 0 ? 3 : length)) {
                    model.decode(&out.back(), 1);
                    out.push_back(model.greedy());
                }
                const auto elapsed = ms(next);
                if (rep < 0) continue;
                std::cout << rep+1 << ',' << modes[mode] << ',' << pos+1 << ',' << q.domain
                          << ',' << q.ids.size() << ',' << prefix.size() << ',' << used
                          << ',' << first << ',' << elapsed << ',';
                for (auto id : out) std::cout << id << ' ';
                std::cout << std::endl;
            }
        }
    }
    return 0;
} catch (const std::exception & e) {
    std::cerr << e.what() << '\n';
    return 1;
}
