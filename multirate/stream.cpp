// Scalar control flow with standard BLAS matrix-vector products. Batch size one.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <limits>
#include <string>
#include <vector>
#include <random>
#include <stdexcept>

using namespace std;
using Bytes = vector<uint8_t>;
using Prob = array<float,256>;
using Clock = chrono::steady_clock;
extern "C" void sgemv_(const char*, const int*, const int*, const float*, const float*,
                       const int*, const float*, const int*, const float*, float*, const int*);

void read_values(istream &in, float *data, size_t n) {
    if (!in.read(reinterpret_cast<char*>(data), n*sizeof(float))) throw runtime_error("Short weights");
}
struct Matrix {
    int rows, cols;
    vector<float> w, b;
    Matrix(istream &in, int m, int n) : rows(m), cols(n), w(m*n), b(m) {
        read_values(in,w.data(),w.size());
        read_values(in,b.data(),b.size());
    }
    void apply(const float *x, float *y) const {
        copy(b.begin(),b.end(),y);
        const float one=1;
        const int inc=1;
        sgemv_("T",&cols,&rows,&one,w.data(),&cols,x,&inc,&one,y,&inc);
    }
};
float sigmoid(float x) { return 1.f/(1.f+expf(-x)); }

template<int N> struct GRU {
    Matrix input, recurrent;
    array<float,N> h{};
    GRU(istream &in, int d):input(in,3*N,d),recurrent(in,3*N,N){}
    void step(const float *x, const GRU &weights) {
        float a[3*N], b[3*N];
        weights.input.apply(x,a);
        weights.recurrent.apply(h.data(),b);
        for(int i=0;i<N;++i) {
            float r=sigmoid(a[i]+b[i]), z=sigmoid(a[N+i]+b[N+i]);
            float candidate=tanhf(a[2*N+i]+r*b[2*N+i]);
            h[i]=candidate+z*(h[i]-candidate);
        }
    }
};

struct Network {
    virtual void clear() = 0;
    virtual void next(uint8_t byte,int t,Prob &p) = 0;
    virtual ~Network() = default;
    static void normalize(Prob &p) {
        float peak=*max_element(p.begin(),p.end()), sum=0;
        for(auto &v:p) { v=expf(v-peak); sum+=v; }
        for(auto &v:p) v/=sum;
    }
};

struct Wide : Network {
    GRU<105> fast;
    Matrix head;
    array<float,257*16> embedding{};
    explicit Wide(istream &in):fast(in,16),head(in,256,105) {
        read_values(in,embedding.data(),embedding.size());
        if(in.peek()!=EOF) throw runtime_error("Extra weights");
    }
    void clear() override { fast.h.fill(0); }
    void next(uint8_t byte,int,Prob &p) override {
        fast.step(embedding.data()+16*byte,fast);
        head.apply(fast.h.data(),p.data());
        normalize(p);
    }
};

struct Model : Network {
    int stride;
    vector<float> embedding;
    GRU<64> fast;
    Matrix head;
    GRU<192> slow;
    Matrix projection;
    vector<GRU<192>> replicas;
    size_t replica=0;
    array<float,128> history{};
    array<float,64> features{};
    Model(int s,istream &in):stride(s),embedding(257*16),fast(in,64),head(in,256,64),
                             slow(in,128),projection(in,48,192) {
        read_values(in,embedding.data(),embedding.size());
        // The no-slow-stream training control had 48 constant-zero input channels.
        // Remove their columns once, outside the timed loop.
        if(!stride) {
            auto &m=fast.input;
            for(int r=1;r<m.rows;++r)
                copy_n(m.w.begin()+r*m.cols,16,m.w.begin()+r*16);
            m.cols=16;
            m.w.resize(m.rows*16);
        }
        if(in.peek()!=EOF) throw runtime_error("Extra weights");
    }
    void clear() {
        history.fill(0);
        features.fill(0);
        fast.h.fill(0);
        slow.h.fill(0);
    }
    void next(uint8_t byte,int t,Prob &p) {
        const float *e=embedding.data()+16*byte;
        if(stride) {
            move(history.begin()+16,history.end(),history.begin());
            copy_n(e,16,history.begin()+112);
            if(t%stride==0) {
                // The stress control rotates identical copies of the slow matrices.
                // The hidden state and the number of arithmetic operations are unchanged.
                const auto &weights = replicas.empty() ? slow : replicas[(replica++)%replicas.size()];
                slow.step(history.data(),weights);
                projection.apply(slow.h.data(),features.data()+16);
            }
        }
        copy_n(e,16,features.begin());
        fast.step(features.data(),fast);
        head.apply(fast.h.data(),p.data());
        normalize(p);
    }
};

// Three direct-index banks. Each slot stores the exact suffix and up to six successors.
// A collision evicts the previous key. Rare successors beyond six are ignored.
struct alignas(32) Slot {
    uint64_t key=0;
    uint16_t count[6]{};
    uint8_t symbol[6]{};
    uint8_t used=0;
    void add(uint64_t k,uint8_t y) {
        if(k!=key) { *this=Slot{}; key=k; }
        for(int i=0;i<used;++i) if(symbol[i]==y) {
            if(count[i]!=65535) ++count[i];
            return;
        }
        if(used<6) { symbol[used]=y; count[used++]=1; }
    }
    void mix(Prob &p) const {
        int total=0;
        for(int i=0;i<used;++i) total+=count[i];
        const float inv=1.f/(total+4.f);
        for(float &v:p) v*=4.f*inv;
        for(int i=0;i<used;++i) p[symbol[i]]+=count[i]*inv;
    }
};
static_assert(sizeof(Slot)==32);
struct Bank {
    int length, bits;
    vector<Slot> slots;
    Bank(int n,int b):length(n),bits(b),slots(1u<<b){}
    uint64_t key(uint64_t h) const { return h & ((1ULL<<(8*length))-1); }
    size_t index(uint64_t k) const { return (k*11400714819323198485ULL)>>(64-bits); }
};
struct Memory {
    Prob prior{};
    array<Bank,3> banks={Bank(2,12),Bank(4,15),Bank(7,16)};
    explicit Memory(const Bytes &train) {
        prior.fill(1);
        uint64_t h=0;
        for(size_t i=0;i<train.size();++i) {
            ++prior[train[i]];
            for(auto &b:banks) if(i>=size_t(b.length)) {
                auto k=b.key(h);
                b.slots[b.index(k)].add(k,train[i]);
            }
            h=(h<<8)|train[i];
        }
        for(auto &v:prior) v/=float(train.size()+256);
    }
    void next(uint64_t h,int seen,Prob &p) const {
        p=prior;
        for(auto &b:banks) if(seen>=b.length) {
            auto k=b.key(h);
            const Slot &s=b.slots[b.index(k)];
            if(s.used && s.key==k) s.mix(p);
        }
    }
};

struct Predictor {
    string name;
    Network *model;
    const Memory *memory;
    float alpha;
    uint64_t history=0;
    void step(uint8_t x,int t,Prob &p) {
        if(!t) { history=0; if(model) model->clear(); }
        if(model) model->next(x,t,p);
        if(memory) {
            history=(history<<8)|x;
            Prob m;
            memory->next(history,t+1,m);
            if(!model) p=m;
            else for(int i=0;i<256;++i) p[i]=p[i]*(1-alpha)+m[i]*alpha;
        }
    }
};

// Pick one global mixing weight on the validation split only.
float tune(Network &model,const Memory &memory,const Bytes &val) {
    array<double,21> loss{};
    Predictor a{"",&model,nullptr,0}, b{"",nullptr,&memory,1};
    for(size_t i=0;i+1<val.size();++i) {
        Prob p,q;
        a.step(val[i],i%64,p);
        b.step(val[i],i%64,q);
        auto y=val[i+1];
        for(int j=0;j<=20;++j) loss[j]-=log((p[y]*(20-j)+q[y]*j)/20.);
    }
    return (min_element(loss.begin(),loss.end())-loss.begin())/20.f;
}

double score(Predictor &pred,const Bytes &test,ofstream &out) {
    double loss=0;
    for(size_t i=0;i+1<test.size();++i) {
        Prob p;
        pred.step(test[i],i%64,p);
        float prob=p[test[i+1]];
        if(!(prob>0 && prob<=1.0001)) throw runtime_error("Invalid next-byte probability");
        loss-=log2(prob);
        out.write(reinterpret_cast<char*>(&prob),sizeof(prob));
    }
    return loss/(test.size()-1);
}

double time_stream(Predictor &pred,const Bytes &test,size_t offset,int steps) {
    double check=0;
    auto start=Clock::now();
    for(int t=0;t<steps;++t) {
        Prob p;
        pred.step(test[offset+t],t%64,p);
        check+=p[test[offset+t+1]];
    }
    auto elapsed=chrono::duration<double,nano>(Clock::now()-start).count();
    if(!(check>0)) throw runtime_error("Bad checksum");
    return elapsed/steps;
}

int main(int argc,char **argv) try {
    if(argc!=2 && argc!=4) throw runtime_error("Need result directory or directory, input and lookup output");
    string dir=string(argv[1])+"/";
    ifstream corpus(dir+"corpus.txt",ios::binary);
    Bytes text((istreambuf_iterator<char>(corpus)),istreambuf_iterator<char>());
    if(text.size()!=1115394) throw runtime_error("Unexpected corpus");
    size_t a=text.size()*9/10,b=text.size()*19/20;
    Memory mem(Bytes(text.begin(),text.begin()+a));
    if(argc==4) {
        ifstream input(argv[2],ios::binary);
        Bytes sample((istreambuf_iterator<char>(input)),istreambuf_iterator<char>());
        if(sample.size()<2) throw runtime_error("Empty transfer sample");
        Predictor lookup{"lookup",nullptr,&mem,1};
        ofstream out(argv[3],ios::binary);
        score(lookup,sample,out);
        out.close();
        return out ? 0 : 1;
    }
    Bytes val(text.begin()+a,text.begin()+b),test(text.begin()+b,text.end());
    ofstream scores(dir+"scores.csv"), times(dir+"timing.csv");
    scores << setprecision(12) << "seed,mode,alpha,bits_per_byte\n";
    times << setprecision(12) << "seed,mode,round,ns_per_byte\n";
    for(int seed:{17,41}) {
        vector<Model> models;
        models.reserve(5);
        vector<Predictor> preds={{"lookup",nullptr,&mem,1}};
        for(int stride:{0,1,8}) {
            string name="stride"+to_string(stride);
            ifstream stream(dir+"seed"+to_string(seed)+"_"+name+".bin",ios::binary);
            models.emplace_back(stride,stream);
            Model *m=&models.back();
            float alpha=tune(*m,mem,val);
            preds.push_back({name,m,nullptr,0});
            preds.push_back({name+"_lookup",m,&mem,alpha});
        }
        ifstream weights(dir+"seed"+to_string(seed)+"_wide.bin",ios::binary);
        Wide wide(weights);
        preds.push_back({"wide",&wide,nullptr,0});
        preds.push_back({"wide_lookup",&wide,&mem,tune(wide,mem,val)});
        // Compare identical predictions with a working set much larger than the reported L3.
        for(int i:{1,2}) {
            models.push_back(models[i]);
            auto &copy=models.back();
            copy.replicas.assign(128,copy.slow);
            preds.push_back({"stride"+to_string(copy.stride)+"_stress",&copy,nullptr,0});
        }
        for(auto &p:preds) {
            ofstream out(dir+to_string(seed)+"_"+p.name+".prob",ios::binary);
            double bits=score(p,test,out);
            if(!out) throw runtime_error("Write failed");
            scores<<seed<<','<<p.name<<','<<p.alpha<<','<<bits<<endl;
            time_stream(p,test,0,1024);
        }
        // Balanced first-order carryover, with a disjoint text slice each round.
        const int order[] = {0,1,10,2,9,3,8,4,7,5,6};
        for(int round=0;round<22;++round) {
            for(int j=0;j<11;++j) {
                auto &p=preds[(round+order[round<11 ? j : 10-j])%11];
                double ns=time_stream(p,test,round*2496,2496);
                times<<seed<<','<<p.name<<','<<round<<','<<ns<<endl;
            }
        }
    }
    return scores && times ? 0 : 1;
} catch(const exception &e) {
    cerr<<e.what()<<'\n';
    return 1;
}
