// A shared prompt plus independent generation branches using the llama.cpp public API.
#include "../../bench/model.hpp"
#include <sstream>

struct Writer {
    std::unique_ptr<llama_model,decltype(&llama_model_free)> model{nullptr,llama_model_free};
    std::unique_ptr<llama_context,decltype(&llama_free)> ctx{nullptr,llama_free};
    const llama_vocab *vocab;
    llama_batch b;
    int size;
    Tokens stops;
    Writer(const char *path,int slots){
        auto mp=llama_model_default_params();
        mp.n_gpu_layers=0;
        model.reset(llama_model_load_from_file(path,mp));
        if(!model) throw std::runtime_error("model load");
        vocab=llama_model_get_vocab(model.get());
        size=llama_vocab_n_tokens(vocab);
        for(int y=0;y<size;y++) if(llama_vocab_is_eog(vocab,y)) stops.push_back(y);
        auto p=llama_context_default_params();
        p.n_ctx=4096;p.n_seq_max=slots;p.kv_unified=true;
        p.n_threads=p.n_threads_batch=4;
        p.n_batch=p.n_ubatch=512;
        p.offload_kqv=p.op_offload=false;
        ctx.reset(llama_init_from_model(model.get(),p));
        if(!ctx) throw std::runtime_error("context");
        b=llama_batch_init(512,0,slots);
    }
    ~Writer(){llama_batch_free(b);}
    Tokens tokenize(const std::string &s){
        Tokens v(s.size()+32);
        int n=llama_tokenize(vocab,s.c_str(),s.size(),v.data(),v.size(),false,true);
        if(n<1||n>512) throw std::runtime_error("prompt length");
        v.resize(n);
        return v;
    }
    void add(int token,int pos,int branch,int count,bool want){
        int i=b.n_tokens++;
        if(i>=512) throw std::runtime_error("batch capacity");
        b.token[i]=token;b.pos[i]=pos;b.logits[i]=want;b.n_seq_id[i]=count;
        for(int j=0;j<count;j++) b.seq_id[i][j]=branch+j;
    }
    void decode(){
        if(!b.n_tokens||llama_decode(ctx.get(),b)) throw std::runtime_error("decode");
        llama_synchronize(ctx.get());
        b.n_tokens=0;
    }
    int choose(int row,bool fixed){
        auto scores=llama_get_logits_ith(ctx.get(),row);
        if(!scores) throw std::runtime_error("missing scores");
        if(fixed) for(int t:stops) scores[t]=-INFINITY;
        auto p=std::max_element(scores,scores+size);
        if(!std::isfinite(*p)) throw std::runtime_error("bad logits");
        int y=p-scores;
        return llama_vocab_is_eog(vocab,y)?-1:y;
    }
    void run(std::vector<Tokens> &req,int cap,bool serial,bool fixed){
        llama_memory_clear(llama_get_memory(ctx.get()),true);
        const int n=req.size();
        int common=0;
        if(n>1){
            common=req[0].size()-1;
            for(const auto &r:req){
                common=std::min(common,int(r.size())-1);
                for(int j=0;j<common;j++) if(r[j]!=req[0][j]){common=j;break;}
            }
        }
        if(common){
            for(int j=0;j<common;j++) add(req[0][j],j,0,n,false);
            decode();
        }
        std::cout<<"prompt "<<common;
        for(auto &r:req) std::cout<<" "<<r.size();
        std::cout<<std::endl;
        Tokens next(n,-1);
        std::vector<int> rows(n);
        int width=serial?1:n;
        for(int begin=0;begin<n;begin+=width){
            std::vector<int> active;
            for(int i=begin;i<begin+width;i++) active.push_back(i);
            for(int step=0;step<cap&&!active.empty();step++){
                for(int i:active){
                    int len=req[i].size();
                    if(!step){
                        for(int j=common;j<len;j++) add(req[i][j],j,i,1,j+1==len);
                    }else add(next[i],len+step-1,i,1,true);
                    rows[i]=b.n_tokens-1;
                }
                decode();
                std::ostringstream line;
                line<<"round";
                for(int i:active){
                    if(llama_memory_seq_pos_max(llama_get_memory(ctx.get()),i)!=int(req[i].size())+step-1)
                        throw std::runtime_error("position");
                    next[i]=choose(rows[i],fixed);
                    line<<" "<<std::dec<<i<<":"<<next[i]<<":";
                    if(next[i]>=0){
                        char buf[2048];
                        int length=llama_token_to_piece(vocab,next[i],buf,sizeof(buf),0,true);
                        if(length<0) throw std::runtime_error("bad piece");
                        for(int j=0;j<length;j++)
                            line<<std::hex<<std::setw(2)<<std::setfill('0')<<int((unsigned char)buf[j]);
                    }
                }
                std::cout<<line.str()<<std::endl;
                active.erase(std::remove_if(active.begin(),active.end(),[&](int i){return next[i]<0;}),active.end());
            }
        }
        std::cout<<"end "<<peak_kib()<<std::endl;
    }
};

int main(int argc,char **argv) try {
    if(argc!=3) return 2;
    llama_backend_init();
    Writer small(argv[1],16),large(argv[2],1);
    std::cout<<"ready"<<std::endl;
    char model,mode;
    int cap,n;
    while(std::cin>>model>>mode>>cap>>n){
        if(cap<1||cap>384||n<1||n>(model=='s'?16:1)) throw std::runtime_error("job size");
        Writer &w=model=='s'?small:large;
        std::vector<Tokens> req;
        for(int i=0;i<n;i++){
            int length;
            if(!(std::cin>>length)||length<=0||length>16384||std::cin.get()!='\n') throw std::runtime_error("header");
            std::string s(length,' ');
            if(!std::cin.read(s.data(),length)) throw std::runtime_error("input");
            req.push_back(w.tokenize(s));
        }
        w.run(req,cap,mode=='S',mode=='F');
    }
    return std::cin.eof()?0:1;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
