// Channel interventions through the stock llama.cpp evaluation callback.
// No new matrix operations. A mask tests behaviour, not sparse kernel speed.
#include "../../bench/model.hpp"
#include "ggml-backend.h"
#include "gguf.h"
#include <fstream>
#include <filesystem>
#include <array>
#include <numeric>
#include <cstdio>

constexpr int L=16,W=6912,H=1536,G=32;
using F=std::vector<float>;
using Mask=std::vector<unsigned char>;
using Rank=std::vector<int>;
using ns=std::chrono::nanoseconds;
long long elapsed(Clock::time_point t){return std::chrono::duration_cast<ns>(Clock::now()-t).count();}
void check(bool x,const char *msg){if(!x)throw std::runtime_error(msg);}
Mask choose(const F &v,int keep){
    Rank idx(v.size());
    std::iota(idx.begin(),idx.end(),0);
    std::nth_element(idx.begin(),idx.begin()+keep,idx.end(),[&](int a,int b){
        return v[a]!=v[b]?v[a]>v[b]:a<b;
    });
    Mask out(v.size());
    for(int i=0;i<keep;i++) out[idx[i]]=1;
    return out;
}
struct Trace{
    std::string mode;
    int layer=0,step=0;
    long long select=0;
    std::array<Mask,L> plan;
    std::array<F,L> signal;
    std::array<std::vector<double>,L> calibration;
    std::array<int,L> counts{};
    Trace(){for(auto &s:calibration) s.assign(W,0.0);}
    static bool capture(ggml_tensor *t,bool ask,void *ctx){
        int j=-1;
        if(std::sscanf(t->name,"ffn_swiglu-%d",&j)!=1)return !ask;
        if(ask)return true;
        auto &s=*static_cast<Trace*>(ctx);
        check(j==s.layer++&&j<L&&t->type==GGML_TYPE_F32&&t->ne[0]==W&&t->ne[1]>=1&&
              t->ne[2]==1&&t->ne[3]==1&&ggml_is_contiguous(t),"unexpected activation");
        const int n=int(t->ne[1]);
        if(s.step)check(n==1,"one decode position");
        const bool train=s.mode=="train",profile=s.mode=="profile";
        const bool prompt=s.mode=="prompt",oracle=s.mode=="current",fixed=s.mode=="fixed";
        auto begin=Clock::now();
        if((prompt&&s.step==0)||(oracle&&s.step>0)||train||profile||fixed){
            F x(n*W);
            ggml_backend_tensor_get(t,x.data(),0,x.size()*4);
            if(!fixed){
                F v(W,0.f);
                for(int r=0;r<n;r++)for(int a=0;a<W;a++){
                    float y=x[r*W+a];
                    v[a]+=y*y;
                }
                if(train){
                    for(int a=0;a<W;a++)s.calibration[j][a]+=v[a];
                    s.counts[j]+=n;
                }else if(profile)s.signal[j]=std::move(v);
                else s.plan[j]=choose(v,W/4);
            }
            if(prompt||oracle)s.select+=elapsed(begin);
            if(fixed||(oracle&&s.step)){
                for(int r=0;r<n;r++)for(int a=0;a<W;a++)if(!s.plan[j][a])x[r*W+a]=0;
                ggml_backend_tensor_set(t,x.data(),0,x.size()*4);
            }
        }else if(prompt&&s.step){
            F x(W);
            ggml_backend_tensor_get(t,x.data(),0,x.size()*4);
            for(int a=0;a<W;a++)if(!s.plan[j][a])x[a]=0;
            ggml_backend_tensor_set(t,x.data(),0,x.size()*4);
        }
        return true;
    }
};
void hex(const char *data,int n){
    for(int i=0;i<n;i++)std::cout<<std::hex<<std::setfill('0')<<std::setw(2)<<int((unsigned char)data[i]);
    std::cout<<std::dec;
}
void infer(const char *path,const std::string &mode,const char *aux){
    Model m(path,4);
    Trace t;
    t.mode=mode;
    bool hook=mode!="plain";
    if(hook){
        check(llama_model_n_layer(m.model.get())==L,"wrong layers");
        auto p=llama_context_default_params();
        p.n_ctx=2048;p.n_batch=p.n_ubatch=256;
        p.n_threads=p.n_threads_batch=4;
        p.offload_kqv=p.op_offload=false;
        p.cb_eval=Trace::capture;p.cb_eval_user_data=&t;
        m.ctx.reset(llama_init_from_model(m.model.get(),p));
        check(bool(m.ctx),"callback context");
    }
    if(mode=="fixed"){
        std::ifstream f(aux,std::ios::binary);
        for(auto &mask:t.plan){
            mask.resize(W);
            f.read((char*)mask.data(),W);
            check(f&&std::count(mask.begin(),mask.end(),1)==W/4,"fixed mask");
        }
    }
    std::ofstream out;
    if(mode=="train"||mode=="profile"){
        check(!std::filesystem::exists(aux),"auxiliary file exists");
        out.open(aux,std::ios::binary);
        check(bool(out),"file open");
    }
    std::cout<<"ready"<<std::endl;
    int q,cap,n;
    while(std::cin>>q>>cap>>n){
        check(n>0&&n<=8192&&cap>0&&cap<=128&&std::cin.get()=='\n',"header");
        std::string s(n,' ');
        check(bool(std::cin.read(s.data(),n)),"chat");
        llama_memory_clear(m.memory(),true);
        Tokens ids(n+16);
        int len=llama_tokenize(m.vocab,s.data(),s.size(),ids.data(),ids.size(),false,true);
        check(len>=1&&len<=256,"input length");
        ids.resize(len);
        std::string stop="cap";
        t.select=0;
        int steps=0;
        for(int j=0;j<cap;j++){
            t.step=j;
            t.layer=0;
            m.decode(ids.data(),ids.size());
            check(!hook||t.layer==L,"missing activations");
            steps++;
            if(mode=="profile"&&q>=0&&(j==0||(j&(j-1))==0||((j-1)&(j-2))==0)){
                out.write((char*)&q,4);out.write((char*)&j,4);
                for(auto &v:t.signal)out.write((char*)v.data(),W*4);
                check(bool(out),"profile write");
            }
            auto p=llama_get_logits_ith(m.ctx.get(),-1);
            check(p!=nullptr,"logits");
            int best=std::max_element(p,p+m.size)-p;
            check(std::isfinite(p[best]),"nonfinite");
            if(llama_vocab_is_eog(m.vocab,best)){stop="eog";break;}
            char buf[2048];
            int size=llama_token_to_piece(m.vocab,best,buf,sizeof(buf),0,true);
            check(size>=0,"piece");
            std::cout<<best<<" ";hex(buf,size);std::cout<<std::endl;
            ids.assign(1,best);
        }
        std::cout<<"end "<<len<<" "<<steps<<" "<<stop<<" "<<t.select<<" "<<peak_kib()<<std::endl;
    }
    if(mode=="train"){
        for(int j=0;j<L;j++){
            out.write((char*)&t.counts[j],4);
            out.write((char*)t.calibration[j].data(),W*8);
        }
        check(bool(out),"write training");
    }
    check(std::cin.eof(),"bad input");
}
// Retain whole Q4_0 blocks, preserving their scales and packed bytes exactly.
void compact(const char *file,const char *maskfile,const char *dest){
    check(!std::filesystem::exists(dest),"output exists");
    std::ifstream input(file,std::ios::binary),mf(maskfile,std::ios::binary);
    std::array<Rank,L> picks;
    int k=0;
    for(auto &groups:picks){
        for(int j=0;j<W/G;j++){
            int bit=mf.get();
            check(bit==0||bit==1,"mask");
            for(int u=1;u<G;u++)check(mf.get()==bit,"split quantization block");
            if(bit)groups.push_back(j);
        }
        if(!k)k=groups.size()*G;
        check(k>0&&k==int(groups.size())*G,"mask width");
    }
    check(mf.peek()==EOF,"extra mask");
    ggml_context *src=nullptr;
    auto meta=gguf_init_from_file(file,{true,&src});
    check(meta&&src&&input,"read metadata");
    auto out=gguf_init_empty();
    auto shapes=ggml_init({2ul<<20,nullptr,true});
    gguf_set_kv(out,meta);
    gguf_set_val_u32(out,"lfm2.feed_forward_length",k);
    std::vector<int> layer,kind;
    long long total=0,ff=0,other=0;
    for(int i=0;i<gguf_get_n_tensors(meta);i++){
        auto name=gguf_get_tensor_name(meta,i);
        auto t=ggml_get_tensor(src,name);
        total+=ggml_nbytes(t);
        int l=-1,f=0;
        std::string key(name);
        if(std::sscanf(name,"blk.%d.",&l)==1){
            auto base="blk."+std::to_string(l)+".ffn_";
            if(key==base+"up.weight"||key==base+"gate.weight")f=1;
            if(key==base+"down.weight")f=2;
        }
        if(f){
            check(l>=0&&l<L&&t->type==GGML_TYPE_Q4_0&&t->ne[0]==(f==1?H:W)&&t->ne[1]==(f==1?W:H),"layout");
            ff+=ggml_nbytes(t);
            auto v=ggml_new_tensor_2d(shapes,t->type,f==1?H:k,f==1?k:H);
            ggml_set_name(v,name);
            gguf_add_tensor(out,v);
        }else{
            other+=ggml_nbytes(t);
            gguf_add_tensor(out,t);
        }
        layer.push_back(l);kind.push_back(f);
    }
    check(ff==3LL*L*H/G*18*W&&total==ff+other,"byte ledger");
    check(gguf_write_to_file(out,dest,true),"header write");
    auto offset=gguf_get_meta_size(out);
    std::ofstream output(dest,std::ios::binary|std::ios::app);
    for(int i=0;i<gguf_get_n_tensors(meta);i++){
        auto t=ggml_get_tensor(src,gguf_get_tensor_name(meta,i));
        std::vector<char> data(ggml_nbytes(t));
        input.seekg(gguf_get_data_offset(meta)+gguf_get_tensor_offset(meta,i));
        check(bool(input.read(data.data(),data.size())),"short tensor");
        check(size_t(output.tellp())==offset+gguf_get_tensor_offset(out,i),"offset");
        if(!kind[i])output.write(data.data(),data.size());
        else{
            auto &blocks=picks[layer[i]];
            if(kind[i]==1){
                for(auto block:blocks)output.write(data.data()+block*H*18,H*18);
            }else{
                for(int row=0;row<H;row++)for(auto block:blocks)
                    output.write(data.data()+(row*(W/G)+block)*18,18);
            }
        }
        while(output&&size_t(output.tellp())%gguf_get_alignment(out))output.put(0);
        check(bool(output),"tensor write");
    }
    output.close();check(bool(output),"flush");
    std::cout<<k<<" "<<total<<" "<<ff<<" "<<other<<" "<<other+ff*k/W<<" "<<std::filesystem::file_size(dest)<<std::endl;
    gguf_free(meta);gguf_free(out);ggml_free(src);ggml_free(shapes);
}
int main(int argc,char **argv)try{
    llama_backend_init();
    if(argc==5&&std::string(argv[2])=="compact")compact(argv[1],argv[3],argv[4]);
    else{
        check(argc==4,"arguments");
        infer(argv[1],argv[2],argv[3]);
    }
    return 0;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
