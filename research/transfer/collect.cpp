#include "base.hpp"
int main(int argc,char **argv) try{
    if(argc!=5) return 2;
    llama_backend_init();
    Model big(argv[1],4),small(argv[2],4);
    verify(big); verify(small);
    std::ifstream in(argv[3]);
    std::ofstream out(argv[4],std::ios::binary);
    std::string s;
    int i=0;
    while(std::getline(in,s)){
        auto start=Clock::now();
        save(out,readout(big,false,s));
        save(out,readout(small,true,s));
        out.flush();
        std::cout<<++i<<' '<<ms(start)<<std::endl;
    }
    return in.eof() && i==48?0:1;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
