// Resident CPU models. One job at a time. Send each generated piece immediately.
#include "../../bench/model.hpp"

int main(int argc,char **argv) try {
    if(argc!=4) return 2;
    llama_backend_init();
    Model smol(argv[1],4),liquid(argv[2],4),qwen(argv[3],4);
    std::cout<<"ready"<<std::endl;
    int length,cap;
    char model;
    while(std::cin>>model>>cap>>length){
        if(length<1 || length>16384 || cap<1 || cap>384 || std::cin.get()!='\n' ||
           (model!='s' && model!='l' && model!='q')) throw std::runtime_error("Bad job");
        std::string s(length,' ');
        if(!std::cin.read(s.data(),length)) throw std::runtime_error("Short prompt");
        Model &m=model=='s'?smol:model=='l'?liquid:qwen;
        llama_memory_clear(m.memory(),true);
        Tokens ids(s.size()+16);
        int n=llama_tokenize(m.vocab,s.data(),s.size(),ids.data(),ids.size(),model=='l',true);
        if(n<=0 || n+cap>2048) throw std::runtime_error("Invalid length");
        for(int i=0;i<n;i+=256) m.decode(ids.data()+i,std::min(256,n-i));
        std::string stop="cap";
        for(int k=0;k<cap;k++){
            auto row=llama_get_logits_ith(m.ctx.get(),-1);
            if(!row) throw std::runtime_error("Missing scores");
            auto best=std::max_element(row,row+m.size);
            if(!std::isfinite(*best)) throw std::runtime_error("Invalid score");
            llama_token id=best-row;
            if(llama_vocab_is_eog(m.vocab,id)){stop="eog";break;}
            char buf[2048];
            int size=llama_token_to_piece(m.vocab,id,buf,sizeof(buf),0,true);
            if(size<0) throw std::runtime_error("Bad token");
            std::cout<<id<<" ";
            for(int j=0;j<size;j++)
                std::cout<<std::hex<<std::setfill('0')<<std::setw(2)<<int((unsigned char)buf[j]);
            std::cout<<std::dec<<std::endl;
            if(!std::cout) throw std::runtime_error("Pipe closed");
            if(k+1<cap) m.decode(&id,1);
        }
        std::cout<<"end "<<n<<" "<<stop<<" "<<peak_kib()<<std::endl;
    }
    return std::cin.eof()?0:1;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
