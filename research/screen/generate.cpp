// One local sequence. Input consists only of an opaque key and a rendered chat.
#include "../../bench/model.hpp"
#include <fstream>

int main(int argc, char **argv) try {
    if (argc != 4 && argc != 5) throw std::runtime_error("Expected MODEL INPUT OUTPUT [CAP]");
    const std::string limit = argc == 5 ? argv[4] : "512";
    const auto cap = std::stoul(limit);
    if (cap < 1 || cap > 512 || std::to_string(cap) != limit)
        throw std::runtime_error("Expected a cap from 1 to 512");
    llama_backend_init();
    Model m(argv[1], 4);
    std::ifstream in(argv[2], std::ios::binary);
    std::ofstream out(argv[3]);
    if (!in || !out) throw std::runtime_error("Cannot open stream");
    std::string key;
    int length;
    while (in >> key >> length) {
        if (length <= 0 || length > 100000 || in.get() != '\n')
            throw std::runtime_error("Malformed input");
        std::string text(length, ' ');
        if (!in.read(text.data(), length)) throw std::runtime_error("Incomplete prompt");
        llama_memory_clear(m.memory(), true);
        auto start = Clock::now();
        Tokens ids(length + 16);
        int n = llama_tokenize(m.vocab, text.data(), length, ids.data(), ids.size(), false, true);
        if (n <= 0 || n + 512 > 2048) throw std::runtime_error("Context limit");
        for (int i = 0; i < n; i += 256) m.decode(ids.data() + i, std::min(256, n - i));
        std::string answer;
        Tokens generated;
        std::vector<double> emitted;
        std::string reason = "length";
        while (generated.size() < cap) {
            float *row = llama_get_logits_ith(m.ctx.get(), -1);
            if (!row) throw std::runtime_error("Missing logits");
            auto best = std::max_element(row, row + m.size);
            if (!std::isfinite(*best)) throw std::runtime_error("Bad logits");
            llama_token id = int(best - row);
            if (ms(start) >= 180000) { reason = "timeout"; break; }
            if (llama_vocab_is_eog(m.vocab, id)) { reason = "eog"; break; }
            char buf[2048];
            int count = llama_token_to_piece(m.vocab, id, buf, sizeof(buf), 0, true);
            if (count < 0) throw std::runtime_error("Piece too long");
            answer.append(buf, count);
            generated.push_back(id);
            emitted.push_back(ms(start));
            if (generated.size() < cap) m.decode(&id, 1);
        }
        auto elapsed = ms(start);
        out << std::setprecision(12) << key << '\t' << n << '\t' << reason << '\t'
            << elapsed << '\t' << peak_kib() << '\t';
        for (unsigned char c : answer)
            out << std::hex << std::setw(2) << std::setfill('0') << int(c);
        out << std::dec << '\t';
        for (auto id : generated) out << id << ',';
        out << '\t';
        for (double t : emitted) out << t << ',';
        out << std::endl;
        if (!out) throw std::runtime_error("Write failed");
    }
    return in.eof() ? 0 : 1;
} catch (const std::exception &e) {
    std::cerr << e.what() << std::endl;
    return 1;
}
