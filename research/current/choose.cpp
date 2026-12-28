// The same resident models for ordinary answers and two constrained decisions.
#include "../../bench/model.hpp"

int main(int argc,char **argv) try {
    if(argc!=4) return 2;
    llama_backend_init();
    Model smol(argv[1],4),liquid(argv[2],4),qwen(argv[3],4);
    std::cout<<"ready"<<std::endl;
    int length,cap;
    char model;
    while(std::cin>>model>>cap>>length){
        bool select=model=='L'||model=='Q';
        bool small=model=='L'||model=='l';
        if(length<1 || length>16384 || cap<1 || cap>(select?10:128) || std::cin.get()!='\n' ||
           (!select && !small && model!='q')) throw std::runtime_error("Bad job");
        std::string s(length,' ');
        if(!std::cin.read(s.data(),length)) throw std::runtime_error("Short prompt");
        Model &m=small?liquid:qwen;
        llama_memory_clear(m.memory(),true);
        Tokens ids(s.size()+16);
        int n=llama_tokenize(m.vocab,s.data(),s.size(),ids.data(),ids.size(),small,true);
        if(n<=0 || n+128>2048) throw std::runtime_error("Invalid length");
        for(int i=0;i<n;i+=256) m.decode(ids.data()+i,std::min(256,n-i));
        if(select) {
            Tokens digits;
            for(int k=0;k<cap;k++){
                auto t=m.tokenize(std::to_string(k));
                if(t.size()!=1) throw std::runtime_error("Need atomic digits");
                digits.push_back(t.at(0));
            }
            for(int r=0;r<2;r++){
                auto row=llama_get_logits_ith(m.ctx.get(),-1);
                if(!row) throw std::runtime_error("No scores");
                std::cout<<"scores";
                int pick=0;
                for(int i=0;i<cap;i++){
                    float value=row[digits[i]];
                    if(!std::isfinite(value)) throw std::runtime_error("Bad score");
                    std::cout<<" "<<std::setprecision(9)<<value;
                    if(value>row[digits[pick]]) pick=i;
                }
                std::cout<<std::endl;
                if(r==0){
                    Tokens next=m.tokenize(",");
                    next.insert(next.begin(),digits[pick]);
                    m.decode(next.data(),next.size());
                }
            }
            std::cout<<"end "<<n<<" choice "<<peak_kib()<<std::endl;
            continue;
        }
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
                std::cout<<std::hex<<std::setw(2)<<std::setfill('0')<<int((unsigned char)buf[j]);
            std::cout<<std::dec<<std::endl;
            if(k+1<cap) m.decode(&id,1);
        }
        std::cout<<"end "<<n<<" "<<stop<<" "<<peak_kib()<<std::endl;
    }
    return std::cin.eof()?0:1;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
