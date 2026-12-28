#include "../../bench/model.hpp"
#include <fstream>
// Two resident checkpoints. Each request starts with empty model memory.
int main(int argc,char **argv) try{
    if(argc!=3) return 2;
    llama_backend_init();
    Model small(argv[1],4),big(argv[2],4);
    char method;
    int length;
    std::string key;
    while(std::cin>>key>>method>>length){
        if(length<1 || length>8192 || std::cin.get()!='\n' || (method!='s' && method!='b'))
            throw std::runtime_error("Bad job");
        std::string s(length,' ');
        if(!std::cin.read(s.data(),length)) throw std::runtime_error("Short prompt");
        Model &m=method=='s'?small:big;
        auto start=Clock::now();
        llama_memory_clear(m.memory(),true);
        auto ids=m.tokenize(s);
        m.decode(ids.data(),ids.size());
        std::string answer,stop="cap";
        Tokens chosen;
        std::vector<double> times;
        std::vector<int> ends;
        for(int k=0;k<96;k++){
            auto row=llama_get_logits_ith(m.ctx.get(),-1);
            if(!row) throw std::runtime_error("Missing scores");
            auto best=std::max_element(row,row+m.size);
            if(!std::isfinite(*best)) throw std::runtime_error("Invalid score");
            llama_token id=best-row;
            if(llama_vocab_is_eog(m.vocab,id)){stop="eog";break;}
            char buf[2048];
            int n=llama_token_to_piece(m.vocab,id,buf,sizeof(buf),0,true);
            if(n<0) throw std::runtime_error("Invalid piece");
            answer.append(buf,n);
            chosen.push_back(id);
            ends.push_back(answer.size());
            times.push_back(ms(start));
            if(k+1<96) m.decode(&id,1);
        }
        double elapsed=ms(start);
        std::cout<<std::setprecision(13)<<key<<'\t'<<ids.size()<<'\t'<<stop<<'\t'<<elapsed<<'\t'<<peak_kib()<<'\t';
        for(unsigned char c:answer) std::cout<<std::hex<<std::setfill('0')<<std::setw(2)<<int(c);
        std::cout<<std::dec<<'\t';
        for(size_t i=0;i<times.size();i++) std::cout<<chosen[i]<<':'<<ends[i]<<':'<<times[i]<<',';
        std::cout<<std::endl;
        if(!std::cout) throw std::runtime_error("Write failed");
    }
    return std::cin.eof()?0:1;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
