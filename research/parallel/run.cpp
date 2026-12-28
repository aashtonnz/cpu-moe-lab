#include "common.hpp"
#include <sstream>

constexpr int dim=1024,classes=384,cap=128;
struct Heads{
    std::array<int,classes> vocab;
    std::vector<float> weights;
    Heads(const char *path,Model &m): weights(3*classes*(dim+1)){
        std::ifstream f(path,std::ios::binary);
        f.read((char*)vocab.data(),4*classes);
        f.read((char*)weights.data(),4*weights.size());
        if(!f || f.peek()!=EOF || llama_model_n_embd(m.model.get())!=dim)
            throw std::runtime_error("Bad predictor dimensions");
        for(auto id:vocab)
            if(id<0 || id>=m.size || llama_vocab_is_eog(m.vocab,id)) throw std::runtime_error("Bad vocabulary");
    }
    int guess(float *x,int h)const{
        const float *p=weights.data()+h*classes*(dim+1);
        float best=-INFINITY;
        int result=-1;
        for(int i=0;i<classes;i++,p+=dim+1){
            float sum=p[dim];
            for(int j=0;j<dim;j++) sum+=p[j]*x[j];
            if(sum>best){ best=sum; result=vocab[i]; }
        }
        if(result<0 || !std::isfinite(best)) throw std::runtime_error("Bad scores");
        return result;
    }
};
struct Event{
    int before,accepted;
    Tokens offers;
    double end;
};
struct Result{
    Tokens ids;
    std::string text,stop="cap";
    int n;
    std::vector<Event> events;
    double first=0,elapsed=0,predict=0,check=0;
};
void emit(Result &r,Model &m,int id){
    char buf[2048];
    int len=llama_token_to_piece(m.vocab,id,buf,sizeof(buf),0,true);
    if(len<0) throw std::runtime_error("Long piece");
    r.text.append(buf,len);
    r.ids.push_back(id);
}
Result run(Model &m,const Heads &heads,const std::string &s,char method,const Tokens *hint){
    auto t=Clock::now();
    Result r;
    r.n=start(m,s);
    auto id=top(m);
    if(llama_vocab_is_eog(m.vocab,id)) throw std::runtime_error("Empty");
    emit(r,m,id);
    r.first=ms(t);
    // First token is processed alone. All subsequent rounds start with a
    // confirmed token and (for the learned method) the state that chose it.
    bool learned=method=='L';
    if(learned) llama_set_embeddings(m.ctx.get(),true);
    m.decode(&id,1);
    id=top(m);
    int row=0;
    while(!llama_vocab_is_eog(m.vocab,id)){
        int b=r.ids.size();
        emit(r,m,id);
        if(b+1==cap) break;
        int k=std::min(cap-b-2,method=='S'?0:method=='B'?7:3);
        Event ev{b,0,{},0};
        auto p=Clock::now();
        if(learned && k){
            float *x=state(m,row);
            for(int j=0;j<k;j++) ev.offers.push_back(heads.guess(x,j));
        }else if(hint){
            for(int j=0;j<k && b+1+j<int(hint->size());j++) ev.offers.push_back(hint->at(b+1+j));
        }
        r.predict+=ms(p);
        Tokens batch{id};
        batch.insert(batch.end(),ev.offers.begin(),ev.offers.end());
        p=Clock::now();
        // Public llama.cpp decode with logits requested for all batch rows.
        if(batch.size()==1) m.decode(&id,1);
        else{
            auto data=llama_batch_get_one(batch.data(),batch.size());
            int8_t flags[8]={1,1,1,1,1,1,1,1};
            data.logits=flags;
            if(llama_decode(m.ctx.get(),data)) throw std::runtime_error("Verification failed");
            llama_synchronize(m.ctx.get());
        }
        row=0;
        id=top(m,row);
        while(row<int(ev.offers.size()) && id==ev.offers[row]){
            emit(r,m,id);
            id=top(m,++row);
        }
        if(row<int(ev.offers.size())) m.trim(r.n+b+1+row);
        r.check+=ms(p);
        ev.accepted=row;
        ev.end=ms(t);
        r.events.push_back(std::move(ev));
    }
    if(llama_vocab_is_eog(m.vocab,id)) r.stop="eog";
    r.elapsed=ms(t);
    return r;
}
void save(std::ostream &out,int i,char method,const Result &r){
    out<<std::setprecision(12)<<i<<'\t'<<method<<'\t'<<r.n<<'\t'<<r.stop<<'\t'
       <<r.first<<'\t'<<r.elapsed<<'\t'<<r.predict<<'\t'<<r.check<<'\t'<<peak_kib()<<'\t';
    for(unsigned char c:r.text) out<<std::hex<<std::setfill('0')<<std::setw(2)<<int(c);
    out<<std::dec<<'\t';
    for(int x:r.ids) out<<x<<',';
    out<<'\t';
    for(auto &e:r.events){
        out<<e.before<<':'<<e.accepted<<':'<<e.end<<':';
        for(int x:e.offers) out<<x<<',';
        out<<';';
    }
    out<<std::endl;
    if(!out) throw std::runtime_error("Write failed");
}
int main(int argc,char **argv) try{
    if(argc!=5) return 2;
    llama_backend_init();
    Model m(argv[1],4);
    Heads heads(argv[2],m);
    std::ifstream in(argv[3]);
    std::ofstream out(argv[4]);
    std::string s;
    std::array<Tokens,15> hints;
    for(char method:std::string("SL")) run(m,heads,"Write one sentence about snowfall.",method,nullptr);
    while(std::getline(in,s)){
        std::istringstream line(s);
        int i;
        char method;
        if(!(line>>i>>method) || line.get()!='\t' || !std::getline(line,s)) throw std::runtime_error("Bad job");
        auto &h=hints.at(i);
        bool priv=method=='A'||method=='B';
        if(priv && h.empty()) throw std::runtime_error("Missing hints");
        Result r=run(m,heads,s,method,priv?&h:nullptr);
        if(method=='R') h=r.ids;
        save(out,i,method,r);
    }
    return in.eof()?0:1;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
