// Reuse only complete, token-identical input blocks. No past output survives a request.
#include "../../bench/model.hpp"
#include <fstream>
#include <sstream>

constexpr int block = 32;
constexpr int cap = 24;

int main(int argc, char **argv) try {
    if (argc != 4) throw std::runtime_error("Expected MODEL INPUT TSV");
    llama_backend_init();
    Model m(argv[1], 4);
    std::ifstream in(argv[2], std::ios::binary);
    std::ofstream out(argv[3]);
    if (!in || !out) throw std::runtime_error("Bad stream");
    std::string key, mode, prior_mode;
    int reset, length;
    Tokens previous;
    while (in >> key >> mode >> reset >> length) {
        if ((mode != "whole" && mode != "split" && mode != "reuse") ||
            (reset != 0 && reset != 1) || (!reset && mode != prior_mode) ||
            length <= 0 || length > 100000 || in.get() != '\n')
            throw std::runtime_error("Invalid input header");
        std::string text(length, ' ');
        if (!in.read(text.data(), length)) throw std::runtime_error("Incomplete input");
        const auto start = Clock::now();
        if (reset) previous.clear();
        Tokens ids(text.size()+16);
        int n = llama_tokenize(m.vocab, text.data(), length, ids.data(), ids.size(), false, true);
        if (n <= 0 || n+cap > 2048) throw std::runtime_error("Prompt outside limits");
        ids.resize(n);
        int common = 0;
        while (common < n && common < int(previous.size()) && ids[common] == previous[common]) ++common;
        // Always decode the final input token for its logits, including on duplicate prompts.
        int kept = mode == "reuse" ? std::min(common,n-1)/block*block : 0;
        if (kept) m.trim(kept);
        else llama_memory_clear(m.memory(), true);
        if (llama_memory_seq_pos_max(m.memory(), 0) != kept-1)
            throw std::runtime_error("Unexpected context after trim");
        int step = mode == "whole" ? 256 : block;
        for (int i=kept; i<n; i+=step) m.decode(ids.data()+i,std::min(n-i,step));
        previous = ids;
        prior_mode = mode;
        std::string answer, stop = "length";
        Tokens generated;
        std::vector<double> times;
        while (generated.size() < cap) {
            const float *row = llama_get_logits_ith(m.ctx.get(), -1);
            if (!row) throw std::runtime_error("No logits");
            auto best = std::max_element(row,row+m.size);
            if (!std::isfinite(*best)) throw std::runtime_error("Bad logits");
            llama_token id = int(best-row);
            if (llama_vocab_is_eog(m.vocab,id)) {stop="eog"; break;}
            char buf[2048];
            int count = llama_token_to_piece(m.vocab,id,buf,sizeof(buf),0,true);
            if (count<0) throw std::runtime_error("Token too long");
            answer.append(buf,count);
            generated.push_back(id);
            times.push_back(ms(start));
            if (generated.size()<cap) m.decode(&id,1);
        }
        const double elapsed=ms(start);
        out << key << '\t' << mode << '\t' << n << '\t' << common << '\t' << kept
            << '\t' << stop << '\t' << std::setprecision(12) << elapsed << '\t' << peak_kib() << '\t';
        for (unsigned char c:answer) out << std::hex << std::setfill('0') << std::setw(2) << int(c);
        out << std::dec << '\t';
        for(auto id:generated) out << id << ',';
        out << '\t';
        for(double t:times) out << t << ',';
        out << std::endl;
        if (!out) throw std::runtime_error("Could not record trace");
    }
    return in.eof()?0:1;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
