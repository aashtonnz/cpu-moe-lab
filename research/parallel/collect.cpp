#include "common.hpp"
// Each record gives the predicted token and the state that chose it.
// Skip the first prediction, which comes directly from prompt processing.
int main(int argc,char **argv) try{
    if(argc!=4) return 2;
    llama_backend_init();
    Model m(argv[1],4);
    int dim=llama_model_n_embd(m.model.get());
    std::ifstream in(argv[2]);
    std::ofstream out(argv[3],std::ios::binary);
    out.write((char*)&dim,4);
    std::string s;
    int q=0;
    while(std::getline(in,s)){
        ++q;
        start(m,s);
        auto id=top(m);
        llama_set_embeddings(m.ctx.get(),true);
        int j=1;
        for(;j<128 && !llama_vocab_is_eog(m.vocab,id);++j){
            m.decode(&id,1);
            id=top(m);
            if(llama_vocab_is_eog(m.vocab,id)) break;
            out.write((char*)&q,4);
            out.write((char*)&id,4);
            out.write((char*)state(m),dim*4);
        }
        out.flush();
        std::cout<<q<<' '<<j<<std::endl;
    }
    return in.eof() && out && q==48 ? 0:1;
}catch(const std::exception &e){ std::cerr<<e.what()<<'\n';return 1; }
