// A local state server. No lookahead, speculation or modification of llama.cpp.
#include "../parallel/common.hpp"
#include <sstream>
int main(int argc,char **argv) try {
    if(argc!=2) return 2;
    llama_backend_init();
    Model m(argv[1],4);
    const int dim=llama_model_n_embd(m.model.get());
    if(dim!=1024) throw std::runtime_error("wrong model");
    std::string s;
    std::cout<<"ready"<<std::endl;
    int used=0;
    while(std::getline(std::cin,s)){
        if(s.size()<3 || s[1]!=' ') throw std::runtime_error("bad input");
        bool reset=s[0]=='P'||s[0]=='Q';
        bool send=s[0]=='P'||s[0]=='B';
        Tokens ids;
        if(reset){
            llama_memory_clear(m.memory(),true);
            used=0;
            ids=m.tokenize(prompt(s.substr(2)));
        }else{
            if(!used || (s[0]!='B'&&s[0]!='T')) throw std::runtime_error("no prompt");
            std::istringstream in(s.substr(2));
            int id;
            while(in>>id){
                if(id<0||id>=m.size) throw std::runtime_error("bad token");
                ids.push_back(id);
            }
        }
        used+=ids.size();
        if(ids.empty()||ids.size()>256||used>2048) throw std::runtime_error("bad size");
        llama_set_embeddings(m.ctx.get(),send);
        m.decode(ids.data(),int(ids.size()));
        auto id=top(m);
        if(llama_vocab_is_eog(m.vocab,id)) id=-1;
        std::cout<<id<<' '<<ids.size()<<' '<<used<<' '<<peak_kib()<<'\n';
        if(send) std::cout.write((const char*)state(m),dim*sizeof(float));
        std::cout.flush();
    }
    return 0;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
