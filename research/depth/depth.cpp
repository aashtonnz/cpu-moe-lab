#include "../../bench/model.hpp"
#include "ggml-cpu.h"
#include "ggml-backend.h"
#include "gguf.h"
#include <array>
#include <cstdio>
#include <fstream>
#include <filesystem>

constexpr int width=2560,layers=36,cut=24,vocab=151936,cap=49;
using Vec=std::array<float,width>;
struct Trace{
    std::array<Vec,layers> states{};
    int count=0;
    bool bad=false;
    static bool capture(ggml_tensor *t,bool ask,void *ptr){
        int j=-1;
        if(std::sscanf(t->name,"l_out-%d",&j)!=1) return !ask;
        if(ask) return true;
        auto &self=*static_cast<Trace*>(ptr);
        if(j<0||j>=layers||j!=self.count||t->type!=GGML_TYPE_F32||t->ne[0]!=width||
            t->ne[1]<1||t->ne[2]!=1||t->ne[3]!=1||t->nb[0]!=sizeof(float)){
            self.bad=true;return false;
        }
        ggml_backend_tensor_get(t,self.states[j].data(),t->nb[1]*(t->ne[1]-1),sizeof(Vec));
        ++self.count;
        return true;
    }
};
void require(bool ok,const char *why){
    if(!ok) throw std::runtime_error(why);
}
void dump(std::ostream &out,const std::string &s){
    for(unsigned char c:s) out<<std::hex<<std::setfill('0')<<std::setw(2)<<int(c);
    out<<std::dec;
}
void generate(const char *file,const char *requests,const char *path,const char *binary){
    Trace trace;
    Model m(file,4);
    const int depth=llama_model_n_layer(m.model.get());
    require((depth==layers||depth==cut)&&m.size==vocab,"Unexpected model");
    std::ofstream states;
    if(binary){
        states.open(binary,std::ios::binary);
        auto p=llama_context_default_params();
        p.n_ctx=2048;
        p.n_batch=p.n_ubatch=256;
        p.n_threads=p.n_threads_batch=4;
        p.offload_kqv=p.op_offload=false;
        p.cb_eval=Trace::capture;
        p.cb_eval_user_data=&trace;
        m.ctx.reset(llama_init_from_model(m.model.get(),p));
        require(m.ctx && states,"No trace context or state file");
    }
    std::ifstream in(requests);
    std::ofstream out(path);
    int i;
    std::string s;
    while(in>>i){
        require(in.get()=='\t'&&bool(std::getline(in,s)),"Malformed input");
        auto start=Clock::now();
        llama_memory_clear(m.memory(),true);
        auto tokens=m.tokenize("<|im_start|>user\n"+s+"<|im_end|>\n<|im_start|>assistant\n");
        int n=tokens.size();
        std::string text;
        for(int j=0;j<(i<0?3:cap);++j){
            trace.count=0;
            m.decode(tokens.data(),tokens.size());
            auto row=llama_get_logits_ith(m.ctx.get(),-1);
            require(row!=nullptr,"No logits");
            int best=std::max_element(row,row+m.size)-row;
            require(std::isfinite(row[best]),"Invalid logits");
            bool end=llama_vocab_is_eog(m.vocab,best);
            std::string piece;
            if(!end){
                char buffer[2048];
                int k=llama_token_to_piece(m.vocab,best,buffer,sizeof(buffer),0,true);
                require(k>=0,"Invalid piece");
                piece.assign(buffer,k);
                text+=piece;
            }
            double elapsed=ms(start);
            if(binary){
                require(!trace.bad&&trace.count==layers,"Missing or unexpected layer");
                if(i>=0){
                    states.write((char*)trace.states.data(),sizeof(trace.states));
                    require(bool(states),"Cannot write states");
                }
            }
            out<<std::setprecision(12)<<i<<'\t'<<j<<'\t'<<n<<'\t'<<best<<'\t'<<row[best]
               <<'\t'<<int(end)<<'\t'<<elapsed<<'\t'<<peak_kib()<<'\t';
            dump(out,piece);out<<'\n';
            if(end) break;
            tokens.assign(1,best);
            start=Clock::now();
        }
        out.flush();
        if(binary) states.flush();
        require(bool(out),"Output failure");
    }
    require(in.eof(),"Input error");
}

struct GGUF{
    ggml_context *tensors=nullptr;
    gguf_context *meta;
    std::ifstream in;
    GGUF(const char *path):meta(gguf_init_from_file(path,{true,&tensors})),in(path,std::ios::binary){
        require(meta&&tensors&&in,"Cannot load GGUF");
    }
    ~GGUF(){gguf_free(meta);ggml_free(tensors);}
    ggml_tensor *get(const char *name){
        auto t=ggml_get_tensor(tensors,name);
        require(t,"Tensor missing");
        return t;
    }
    void read(const char *name,char *dest){
        int idx=gguf_find_tensor(meta,name);
        require(idx>=0,"Bad tensor index");
        in.seekg(gguf_get_data_offset(meta)+gguf_get_tensor_offset(meta,idx));
        require(bool(in.read(dest,ggml_nbytes(get(name)))),"Short tensor");
    }
    ggml_tensor *copy(ggml_context *ctx,const char *name){
        auto t=ggml_dup_tensor(ctx,get(name));
        read(name,(char*)t->data);
        return t;
    }
};
// A separate checkpoint reuses the unchanged shared embeddings, final norm and first 24 layers.
void truncate_model(const char *file,const char *dest){
    require(!std::filesystem::exists(dest),"Truncated output exists");
    GGUF src(file);
    auto meta=gguf_init_empty();
    gguf_set_kv(meta,src.meta);
    gguf_set_val_u32(meta,"qwen3.block_count",cut);
    for(int i=0;i<gguf_get_n_tensors(src.meta);i++){
        auto name=gguf_get_tensor_name(src.meta,i);
        int layer=-1;
        if(std::sscanf(name,"blk.%d.",&layer)==1&&layer>=cut) continue;
        gguf_add_tensor(meta,src.get(name));
    }
    require(gguf_write_to_file(meta,dest,true),"Cannot write header");
    auto offset=std::filesystem::file_size(dest);
    require(offset==gguf_get_meta_size(meta),"Wrong header length");
    std::ofstream out(dest,std::ios::app|std::ios::binary);
    std::vector<char> data;
    for(int i=0;i<gguf_get_n_tensors(meta);i++){
        auto name=gguf_get_tensor_name(meta,i);
        data.resize(ggml_nbytes(src.get(name)));
        src.read(name,data.data());
        require(size_t(out.tellp())==offset+gguf_get_tensor_offset(meta,i),"Wrong tensor offset");
        out.write(data.data(),data.size());
        while(size_t(out.tellp())%gguf_get_alignment(meta)&&out) out.put(0);
        require(bool(out),"Write failed");
    }
    out.close();
    require(bool(out),"Flush failed");
    gguf_free(meta);
}
// Public ggml operators only. One state and one full-vocabulary readout per call.
void project(const char *file,const char *binary,const char *dest){
    GGUF src(file);
    auto ctx=ggml_init({512ul<<20,nullptr,false});
    require(ctx,"No head context");
    auto eps_idx=gguf_find_key(src.meta,"qwen3.attention.layer_norm_rms_epsilon");
    require(eps_idx>=0 && gguf_find_tensor(src.meta,"output.weight")==-1,"Unexpected head");
    float eps=gguf_get_val_f32(src.meta,eps_idx);
    auto matrix=src.copy(ctx,"token_embd.weight");
    auto scale=src.copy(ctx,"output_norm.weight");
    require(matrix->ne[0]==width&&matrix->ne[1]==vocab&&scale->ne[0]==width,"Wrong head shape");
    std::cerr<<ggml_type_name(matrix->type)<<" head bytes "<<ggml_nbytes(matrix)<<" eps "<<eps<<'\n';
    auto x=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,width,1);
    auto y=ggml_mul_mat(ctx,matrix,ggml_mul(ctx,ggml_rms_norm(ctx,x,eps),scale));
    auto graph=ggml_new_graph(ctx);
    ggml_build_forward_expand(graph,y);
    auto plan=ggml_graph_plan(graph,4,nullptr);
    std::vector<uint8_t> work(plan.work_size);
    plan.work_data=work.data();
    std::ifstream in(binary,std::ios::binary);
    std::ofstream out(dest);
    Vec state;
    int t=0;
    while(in.read((char*)state.data(),sizeof(state))){
        auto begin=Clock::now();
        std::memcpy(x->data,state.data(),sizeof(state));
        require(ggml_graph_compute(graph,&plan)==GGML_STATUS_SUCCESS,"Readout error");
        auto row=(float*)y->data;
        int best=std::max_element(row,row+vocab)-row;
        float score=row[best];
        row[best]=-INFINITY;
        int runner=std::max_element(row,row+vocab)-row;
        float gap=score-row[runner];
        row[best]=score;
        double elapsed=ms(begin);
        require(std::isfinite(gap)&&gap>=0,"Bad gap");
        out<<std::setprecision(12)<<t/layers<<'\t'<<1+t%layers<<'\t'<<best<<'\t'<<score<<'\t'
           <<runner<<'\t'<<gap<<'\t'<<elapsed<<'\n';
        if(++t%layers==0) out.flush();
        require(bool(out),"Probe write failed");
    }
    require(in.eof() && in.gcount()==0 && t>0 && t%layers==0,"Incomplete state file");
    ggml_free(ctx);
}
int main(int argc,char **argv) try{
    llama_backend_init();
    require(argc>=4,"Missing arguments");
    std::string op=argv[1];
    if(op=="cut"&&argc==4) truncate_model(argv[2],argv[3]);
    else if(op=="run"&&argc==5) generate(argv[2],argv[3],argv[4],nullptr);
    else if(op=="trace"&&argc==6) generate(argv[2],argv[3],argv[4],argv[5]);
    else if(op=="probe"&&argc==5) project(argv[2],argv[3],argv[4]);
    else throw std::runtime_error("Bad arguments");
    return 0;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
