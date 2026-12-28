// A source reference is a two-byte command. Source data is never interpreted.
#include "../../bench/model.hpp"
#include <array>
#include <fstream>

using Notes = std::array<std::string,4>;
struct Writer {
    bool enabled;
    const Notes &notes;
    bool pending = false;
    std::string text;
    void feed(const std::string &piece) {
        if (!enabled) { text+=piece; return; }
        for (char ch : piece) {
            if (pending) {
                pending=false;
                if (ch>='A' && ch<='D') {
                    text+=notes.at(ch-'A');
                    continue;
                }
                text+='@';
            }
            if (ch=='@') pending=true;
            else text+=ch;
        }
    }
    void finish() { if (pending) text+='@'; pending=false; }
};

void hex(std::ostream &out, const std::string &s) {
    for (unsigned char c:s) out << std::hex << std::setfill('0') << std::setw(2) << int(c);
    out << std::dec;
}

int main(int argc, char **argv) try {
    if (argc!=4) throw std::runtime_error("Expected MODEL REQUESTS OUTPUT");
    llama_backend_init();
    Model m(argv[1],4);
    std::ifstream in(argv[2],std::ios::binary);
    std::ofstream out(argv[3]);
    if (!in || !out) throw std::runtime_error("Bad stream");
    std::string key;
    int enable,length;
    constexpr int cap=144;
    while (in>>key>>enable>>length) {
        if (length<=0 || length>24000 || (enable!=0 && enable!=1) || in.get()!='\n')
            throw std::runtime_error("Invalid input header");
        Notes notes;
        for (auto &s:notes)
            if (!std::getline(in,s) || s.empty() || s.size()>600)
                throw std::runtime_error("Bad note");
        std::string text(length,' ');
        if (!in.read(text.data(),length)) throw std::runtime_error("Incomplete prompt");
        const auto start=Clock::now();
        llama_memory_clear(m.memory(),true);
        Writer writer{bool(enable),notes};
        Tokens ids(text.size()+16);
        int n=llama_tokenize(m.vocab,text.data(),length,ids.data(),ids.size(),false,true);
        if (n<=0 || n+cap>2048) throw std::runtime_error("Prompt outside limits");
        for (int i=0;i<n;i+=256) m.decode(ids.data()+i,std::min(n-i,256));
        std::string raw,stop="length";
        Tokens gen;
        std::vector<double> times;
        std::vector<size_t> ends,raw_ends;
        while (gen.size()<cap) {
            const float *row=llama_get_logits_ith(m.ctx.get(),-1);
            if (!row) throw std::runtime_error("Missing logits");
            auto best=std::max_element(row,row+m.size);
            if (!std::isfinite(*best)) throw std::runtime_error("Bad logits");
            llama_token id=int(best-row);
            if (llama_vocab_is_eog(m.vocab,id)) {stop="eog";break;}
            char buf[2048];
            int size=llama_token_to_piece(m.vocab,id,buf,sizeof(buf),0,true);
            if (size<0) throw std::runtime_error("Token too long");
            gen.push_back(id);
            raw.append(buf,size);
            writer.feed(std::string(buf,size));
            raw_ends.push_back(raw.size());
            ends.push_back(writer.text.size());
            times.push_back(ms(start));
            if (gen.size()<cap) m.decode(&id,1);
        }
        writer.finish();
        double elapsed=ms(start);
        out<<std::setprecision(12)<<key<<'\t'<<n<<'\t'<<stop<<'\t'<<elapsed<<'\t'<<peak_kib()<<'\t';
        hex(out,raw);out<<'\t';hex(out,writer.text);out<<'\t';
        for (size_t j=0;j<gen.size();++j)
            out<<gen[j]<<':'<<raw_ends[j]<<':'<<ends[j]<<':'<<times[j]<<',';
        out<<std::endl;
        if (!out) throw std::runtime_error("Output failure");
    }
    return in.eof()?0:1;
} catch (const std::exception &e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
