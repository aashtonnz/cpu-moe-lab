#include <ctime>
// Single-sequence generation. Stop on the real end-of-generation tokens.
#include "../bench/model.hpp"
#include <fstream>
#include <sstream>

std::string piece(const Model &m,int id) {
    char buf[2048];
    int n=llama_token_to_piece(m.vocab,id,buf,sizeof(buf),0,false);
    if(n<0) throw std::runtime_error("Unexpected token length");
    return std::string(buf,n);
}

int main(int argc,char **argv) try {
    if(argc!=4) throw std::runtime_error("Usage: generate MODEL INPUT OUTPUT");
    llama_backend_init();
    Model m(argv[1],4);
    std::ifstream in(argv[2],std::ios::binary);
    std::ofstream out(argv[3]);
    std::string key;
    int length;
    while(in>>key>>length) {
        if(length<=0 || length>100000 || in.get()!='\n') throw std::runtime_error("Bad record");
        std::string prompt(length,' ');
        if(!in.read(prompt.data(),length)) throw std::runtime_error("Short prompt");
        auto start=Clock::now();
        auto cpu_start=std::clock();
        llama_memory_clear(m.memory(),true);
        Tokens ids(length+10);
        int n=llama_tokenize(m.vocab,prompt.data(),length,ids.data(),ids.size(),false,true);
        if(n<=0 || n+24>2048) throw std::runtime_error("Context length");
        for(int i=0;i<n;i+=256) m.decode(ids.data()+i,std::min(256,n-i));
        double pre=ms(start);
        std::string answer;
        Tokens generated;
        bool stopped=false;
        for(int i=0;i<24;++i) {
            float *p=llama_get_logits_ith(m.ctx.get(),-1);
            if(!p) throw std::runtime_error("No logits");
            auto best=std::max_element(p,p+m.size);
            if(!std::isfinite(*best)) throw std::runtime_error("Bad logit");
            llama_token id=int(best-p);
            if(llama_vocab_is_eog(m.vocab,id)) { stopped=true; break; }
            answer+=piece(m,id);
            generated.push_back(id);
            if(i<23) m.decode(&id,1);
        }
        double elapsed=ms(start);
        double cpu=1000.0*(std::clock()-cpu_start)/CLOCKS_PER_SEC;
        out<<std::setprecision(12)<<key<<'\t'<<n<<'\t'<<generated.size()<<'\t'<<stopped
           <<'\t'<<cpu<<'\t'<<pre<<'\t'<<elapsed<<'\t';
        for(unsigned char c:answer) out<<std::hex<<std::setw(2)<<std::setfill('0')<<int(c);
        out<<std::dec<<'\t';
        for(int id:generated) out<<id<<',';
        out<<std::endl;
        if(!out) throw std::runtime_error("Write failed");
    }
    return in.eof() ? 0 : 1;
} catch(const std::exception &e) {
    std::cerr<<e.what()<<std::endl;
    return 1;
}
