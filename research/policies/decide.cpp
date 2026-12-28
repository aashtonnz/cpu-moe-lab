// Public llama.cpp CPU interface. Only an exact prompt prefix can survive.
#include "../../bench/model.hpp"
#include <cstdio>
#include <sstream>
#include <array>

std::string piece(Model &m,int id){
    std::vector<char> buf(4096);
    int n=llama_token_to_piece(m.vocab,id,buf.data(),buf.size(),0,true);
    if(n<0) throw std::runtime_error("piece");
    return std::string(buf.data(),n);
}

int main(int argc,char **argv)try{
    if(argc!=2)return 2;
    llama_backend_init();
    Model m(argv[1],4);
    Tokens last,labels;
    for(auto c:{"Y","N","U"}){
        auto y=m.tokenize(c);
        if(y.size()!=1||piece(m,y[0])!=c)throw std::runtime_error("label");
        labels.push_back(y[0]);
    }
    std::cout<<"ready";
    for(auto y:labels)std::cout<<' '<<y;
    std::cout<<std::endl;
    int reset,cap,n;
    while(std::cin>>reset>>cap>>n){
        if(std::cin.get()!='\n'||n<1||n>8192||cap<0||cap>80)throw std::runtime_error("header");
        std::string s(n,' ');
        if(!std::cin.read(s.data(),n))throw std::runtime_error("input");
        auto ids=m.tokenize(s);
        int same=0;
        if(!reset)while(same+1<int(ids.size())&&same<int(last.size())&&ids[same]==last[same])same++;
        if(same)m.trim(same);
        else llama_memory_clear(m.memory(),true);
        m.decode(ids.data()+same,int(ids.size())-same);
        last=ids;
        std::ostringstream out;
        std::string stop=cap?"cap":"choice",text;
        Tokens picks;
        for(int j=0;j<std::max(1,cap);j++){
            auto p=llama_get_logits_ith(m.ctx.get(),-1);
            if(!p)throw std::runtime_error("no logits");
            int y=int(std::max_element(p,p+m.size)-p);
            if(!cap){
                out<<std::setprecision(9);
                for(auto t:labels)out<<' '<<p[t];
                out<<' '<<y;
                y=*std::max_element(labels.begin(),labels.end(),[&](int a,int b){return p[a]<p[b];});
            }
            if(!std::isfinite(p[y]))throw std::runtime_error("scores");
            picks.push_back(y);
            if(llama_vocab_is_eog(m.vocab,y)){stop="end";break;}
            text+=piece(m,y);
            if(j+1<cap)m.decode(&y,1);
        }
        std::cout<<ids.size()<<' '<<same<<' '<<stop<<' '<<peak_kib()<<" x";
        for(unsigned char c:text)std::cout<<std::hex<<std::setw(2)<<std::setfill('0')<<int(c);
        std::cout<<std::dec<<out.str()<<" |";
        for(auto t:picks)std::cout<<' '<<t;
        std::cout<<" |";
        for(auto t:ids)std::cout<<' '<<t;
        std::cout<<std::endl;
    }
    return 0;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
