#pragma once
#include "../../bench/model.hpp"
#include <fstream>
#include <stdexcept>
#include <string>

using Vec=std::vector<float>;
constexpr int yes=7414,no=2308;
struct Readout{
    Vec x;
    double gap;
    int length;
};
inline Readout readout(Model &m,bool small,const std::string &q){
    auto text="<|im_start|>user\nAnswer Yes or No, then explain the decisive fact in one short sentence. Use only the information given.\n"+q+
        "<|im_end|>\n<|im_start|>assistant\n"+(small?"<think>\n\n</think>\n\n":"")+"Decision:";
    llama_memory_clear(m.memory(),true);
    llama_set_embeddings(m.ctx.get(),false);
    Tokens ids=m.tokenize(text);
    m.decode(ids.data(),ids.size()-1);
    llama_set_embeddings(m.ctx.get(),true);
    m.decode(&ids.back(),1);
    auto h=llama_get_embeddings_ith(m.ctx.get(),-1);
    auto logits=llama_get_logits_ith(m.ctx.get(),-1);
    if(!h || !logits) throw std::runtime_error("Missing final state");
    int d=llama_model_n_embd(m.model.get());
    if(d!=(small?1024:2560)) throw std::runtime_error("Unexpected hidden state width");
    Readout r{Vec(h,h+d),logits[yes]-logits[no],int(ids.size())};
    llama_set_embeddings(m.ctx.get(),false);
    return r;
}
inline void verify(Model &m){
    if(m.tokenize(" Yes")!=Tokens{yes} || m.tokenize(" No")!=Tokens{no})
        throw std::runtime_error("Wrong vocabulary");
}
inline void save(std::ostream &out,const Readout &r){
    out.write((const char*)&r.gap,8);
    out.write((const char*)r.x.data(),4*r.x.size());
    if(!out) throw std::runtime_error("Write failed");
}
