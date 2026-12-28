#pragma once
#include "../../bench/model.hpp"
#include <fstream>
#include <array>
#include <stdexcept>

inline int top(Model &m,int i=-1){
    auto p=llama_get_logits_ith(m.ctx.get(),i);
    if(!p) throw std::runtime_error("Missing logits");
    auto q=std::max_element(p,p+m.size);
    if(!std::isfinite(*q)) throw std::runtime_error("Nonfinite maximum");
    return int(q-p);
}
inline std::string prompt(std::string s){
    return "<|im_start|>user\n"+s+"<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
}
inline int start(Model &m,const std::string &s){
    llama_set_embeddings(m.ctx.get(),false);
    llama_memory_clear(m.memory(),true);
    auto tokens=m.tokenize(prompt(s));
    m.decode(tokens.data(),tokens.size());
    return tokens.size();
}
inline float *state(Model &m,int row=-1){
    auto p=llama_get_embeddings_ith(m.ctx.get(),row);
    if(!p) throw std::runtime_error("Missing state");
    return p;
}
