// CPU logits service for fixed Qwen2 weight files with external tokenization.
// A call replaces the tail beginning at offset. One noncausal call per 32-token
// block implements the lower triangular block mask without a model code change.
#include "../../bench/model.hpp"

constexpr int vocab=151936;
int main(int argc,char** argv) try {
    if(argc!=3) return 2;
    bool block=std::string(argv[2])=="block";
    llama_backend_init();
    auto mp=llama_model_default_params();
    mp.n_gpu_layers=0;
    std::unique_ptr<llama_model,decltype(&llama_model_free)> model(
        llama_model_load_from_file(argv[1],mp),llama_model_free);
    if(!model || llama_vocab_n_tokens(llama_model_get_vocab(model.get()))!=vocab)
        throw std::runtime_error("Wrong weights");
    auto cp=llama_context_default_params();
    cp.n_ctx=2048;
    cp.n_batch=cp.n_ubatch=256;
    cp.n_threads=cp.n_threads_batch=4;
    cp.offload_kqv=cp.op_offload=false;
    cp.attention_type=block?LLAMA_ATTENTION_TYPE_NON_CAUSAL:LLAMA_ATTENTION_TYPE_CAUSAL;
    std::unique_ptr<llama_context,decltype(&llama_free)> handle(
        llama_init_from_model(model.get(),cp),llama_free);
    auto ctx=handle.get();
    if(!ctx) throw std::runtime_error("No context");
    auto mem=llama_get_memory(ctx);
    std::cout<<std::setprecision(12)<<"ready"<<std::endl;
    int offset,n;
    std::string flags;
    while(std::cin>>offset>>n>>flags){
        if(n<1 || n>256 || offset<0 || offset+n>2048 || int(flags.size())!=n ||
            (block && (n!=32 || offset%32!=0))) throw std::runtime_error("Invalid block");
        Tokens ids(n);
        for(auto &t:ids)
            if(!(std::cin>>t) || t<0 || t>=vocab) throw std::runtime_error("Invalid token");
        auto start=Clock::now();
        if(offset==0) llama_memory_clear(mem,true);
        else if(!llama_memory_seq_rm(mem,0,offset,-1) ||
                llama_memory_seq_pos_max(mem,0)!=offset-1) throw std::runtime_error("Cache mismatch");
        auto batch=llama_batch_get_one(ids.data(),n);
        std::vector<int8_t> ask(n);
        for(int i=0;i<n;i++) ask[i]=flags[i]!='0';
        batch.logits=ask.data();
        if(llama_decode(ctx,batch)!=0) throw std::runtime_error("Forward pass failed");
        llama_synchronize(ctx);
        double forward=ms(start);
        for(int i=0;i<n;i++) if(ask[i]){
            auto row=llama_get_logits_ith(ctx,i);
            if(!row) throw std::runtime_error("Missing logits");
            auto winner=std::max_element(row,row+vocab);
            if(!std::isfinite(*winner)) throw std::runtime_error("Invalid score");
            double p=1;
            if(flags[i]=='2'){
                double sum=0;
                for(int k=0;k<vocab;k++) sum+=std::exp(row[k]-*winner);
                p=1/sum;
                if(!(p>0)) throw std::runtime_error("Invalid probability");
            }
            std::cout<<i<<':'<<winner-row<<':'<<p<<':'<<*winner<<' ';
        }
        std::cout<<forward<<' '<<peak_kib()<<std::endl;
    }
    return std::cin.eof()?0:1;
} catch(const std::exception &e){ std::cerr<<e.what()<<'\n';return 1; }
