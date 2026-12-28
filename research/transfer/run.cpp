#include "base.hpp"

struct Projection {
    std::vector<double> w;
    Projection(std::istream &in,int d):w(d+1){
        if(!in.read((char*)w.data(),w.size()*8)) throw std::runtime_error("Readout missing");
    }
    double operator()(const Readout &r) const{
        if(r.x.size()+1!=w.size()) throw std::runtime_error("Mismatched state");
        double sum=w.back();
        for(size_t j=0;j<r.x.size();j++) sum+=w[j]*r.x[j];
        if(!std::isfinite(sum)) throw std::runtime_error("Bad projection");
        return sum;
    }
};

int main(int argc,char **argv) try {
    if(argc!=7) return 2;
    llama_backend_init();
    Model big(argv[1],4),small(argv[2],4);
    verify(big);verify(small);
    std::ifstream weights(argv[3],std::ios::binary),jobs(argv[4]);
    Projection b(weights,2560),s(weights,1024);
    if(weights.peek()!=EOF) throw std::runtime_error("Unexpected weight size");
    std::ofstream out(argv[5]),hidden(argv[6],std::ios::binary);
    int index;
    char arm;
    std::string q;
    while(jobs>>index>>arm){
        if(jobs.get()!='\t'||!std::getline(jobs,q)) throw std::runtime_error("Bad job");
        auto t=Clock::now();
        Readout rb{},rs{};
        if(arm=='B'||arm=='L') rb=readout(big,false,q);
        double big_ms=ms(t);
        if(arm!='B') rs=readout(small,true,q);
        double prep=ms(t);
        // All methods have exactly the same two permitted opening tokens.
        // The small writer can freely disagree while explaining the decision.
        double value=0;
        switch(arm){
            case 'B':value=rb.gap;break;
            case 'S':value=rs.gap;break;
            case 'L':value=b(rb);break;
            case 'W':value=s(rs);break;
            case 'Y':value=1;break;
            case 'N':value=-1;break;
            default:throw std::runtime_error("Bad method");
        }
        Model &m=arm=='B'?big:small;
        llama_token id=value>0?yes:no;
        std::string answer,stop="cap";
        Tokens ids;
        double first=0;
        while(true){
            char piece[2048];
            int n=llama_token_to_piece(m.vocab,id,piece,sizeof(piece),0,true);
            if(n<0) throw std::runtime_error("Piece too large");
            answer.append(piece,n);
            ids.push_back(id);
            if(ids.size()==1) first=ms(t);
            if(ids.size()==64) break;
            m.decode(&id,1);
            auto scores=llama_get_logits_ith(m.ctx.get(),-1);
            if(!scores) throw std::runtime_error("Missing logits");
            auto mx=std::max_element(scores,scores+m.size);
            if(!std::isfinite(*mx)) throw std::runtime_error("Nonfinite score");
            id=mx-scores;
            if(llama_vocab_is_eog(m.vocab,id)){stop="eog";break;}
        }
        double elapsed=ms(t);
        if(arm=='L'){save(hidden,rb);save(hidden,rs);hidden.flush();}
        out<<std::setprecision(15)<<index<<'\t'<<arm<<'\t'<<rb.length<<'\t'<<rs.length
           <<'\t'<<value<<'\t'<<big_ms<<'\t'<<prep<<'\t'<<first<<'\t'<<elapsed
           <<'\t'<<stop<<'\t'<<peak_kib()<<'\t';
        for(unsigned char c:answer) out<<std::hex<<std::setfill('0')<<std::setw(2)<<int(c);
        out<<std::dec<<'\t';
        for(int x:ids) out<<x<<',';
        out<<std::endl;
        if(!out) throw std::runtime_error("Write failed");
    }
    return jobs.eof()?0:1;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
