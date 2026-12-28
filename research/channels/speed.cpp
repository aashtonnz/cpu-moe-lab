// Identical input positions through all three unmodified public inference paths.
#include "../../bench/model.hpp"
#include <fstream>
#include <array>
#include <iterator>
int main(int argc,char **argv)try{
    if(argc!=5)return 2;
    llama_backend_init();
    Model dense(argv[1],4),mid(argv[2],4),small(argv[3],4);
    std::array<Model*,3> models{&dense,&mid,&small};
    std::ifstream source(argv[4]);
    std::string s((std::istreambuf_iterator<char>(source)),{});
    auto ids=dense.tokenize(s);
    if(ids.size()<144||ids!=mid.tokenize(s)||ids!=small.tokenize(s))throw std::runtime_error("tape");
    for(int rep=-1;rep<3;rep++){
        for(int j=0;j<3;j++){
            int id=(std::max(rep,0)+j)%3;
            auto &m=*models[id];
            llama_memory_clear(m.memory(),true);
            m.decode(ids.data(),16);
            int length=rep==-1?8:128;
            std::vector<int> choices;
            choices.reserve(length);
            auto t=Clock::now();
            for(int b=0;b<length;b++){
                m.decode(ids.data()+16+b,1);
                auto p=llama_get_logits_ith(m.ctx.get(),-1);
                if(!p)throw std::runtime_error("no scores");
                auto best=std::max_element(p,p+m.size);
                if(!std::isfinite(*best))throw std::runtime_error("score");
                choices.push_back(int(best-p));
            }
            auto spent=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();
            if(rep<0)continue;
            std::cout<<rep<<" "<<id<<" "<<spent;
            for(auto y:choices)std::cout<<" "<<y;
            std::cout<<std::endl;
        }
    }
    return 0;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
