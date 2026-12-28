#include <memory>
// Reuse the pilot runner verbatim, including its scalar BLAS call and slot layout.
#define main pilot_entry
#include "../stream.cpp"
#undef main

using Table = array<Prob,8>;
using Features = array<float,25>;
using Weights = array<float,8>;
using Gate = array<Features,8>;
enum Mode { Neural, Pilot, Count, Fixed, Learned, MemoryOnly, Modes };
const string names[] = {"neural","pilot","count","fixed","learned","memory"};
const string docs[] = {"pride","sherlock","frankenstein","requests","flask","numpy"};
constexpr int steps=32768;

Bytes read_bytes(const string &path) {
    ifstream f(path,ios::binary);
    if(!f) throw runtime_error(path);
    return Bytes(istreambuf_iterator<char>(f),istreambuf_iterator<char>());
}

struct Online {
    array<unsigned,256> freq{};
    array<array<uint16_t,256>,256> pairs{};
    array<Bank,5> banks={Bank(2,13),Bank(3,14),Bank(4,15),Bank(6,14),Bank(7,14)};
    uint64_t h=0;
    int n=0;
    // On entry h ends immediately before x. Add x as a successor of that history.
    void observe(uint8_t x) {
        ++freq[x];
        if(n) ++pairs[h&255][x];
        for(auto &b:banks) if(n>=b.length) {
            auto k=b.key(h);
            b.slots[b.index(k)].add(k,x);
        }
        h=(h<<8)|x;
        ++n;
    }
    // Back off to shorter histories with escape mass proportional to diversity.
    void predict(Table &p, Features &f) const {
        f[0]=1;
        for(int j=0;j<256;++j) p[0][j]=(freq[j]+0.5f)/(n+128.f);
        f[1]=log1pf(n);
        int total=0, unique=0;
        const auto &row=pairs[h&255];
        for(int c:row) { total+=c; unique+=(c!=0); }
        float inv=total ? 1.f/(total+unique) : 1.f;
        for(int j=0;j<256;++j) p[1][j]=total ? (row[j]+unique*p[0][j])*inv : p[0][j];
        f[2]=log1pf(total);
        f[8]=log1pf(unique);
        int i=1;
        for(const auto &b:banks) {
            ++i;
            p[i]=p[i-1];
            auto k=b.key(h);
            const auto &s=b.slots[b.index(k)];
            if(n<b.length || !s.used || k!=s.key) continue;
            int sum=0;
            for(int j=0;j<s.used;++j) sum+=s.count[j];
            f[i+1]=log1pf(sum);
            f[i+7]=log1pf(s.used);
            float scale=1.f/(sum+s.used);
            for(auto &v:p[i]) v*=s.used*scale;
            for(int j=0;j<s.used;++j) p[i][s.symbol[j]]+=s.count[j]*scale;
        }
    }
};

struct Stream {
    Model &net;
    const Memory &pilot;
    Online online;
    Table p{};
    Weights recent{};
    Features features{};
    Weights weights{};
    // Feature indices 21, 22, 23 and 24 are unavailable to the count-only gate.
    void step(uint8_t x, int t, Mode mode, const Gate &gate, Prob &out) {
        if(t%64==0 && mode!=Count && mode!=MemoryOnly) net.clear();
        if(mode==Pilot || mode==Neural) {
            net.next(x,t%64,out);
            if(mode==Pilot) {
                if(t%64==0) online.h=0;
                online.h=(online.h<<8)|x;
                Prob q;
                pilot.next(online.h,t%64+1,q);
                for(int j=0;j<256;++j) out[j]=0.5f*(out[j]+q[j]);
            }
            return;
        }
        int m=mode==MemoryOnly ? 7 : 8;
        if(t && (mode==Learned || mode==MemoryOnly)) {
            for(int i=0;i<m;++i)
                recent[i]=0.96875f*recent[i]-0.03125f*logf(max(p[i][x],1e-30f));
        }
        online.observe(x);
        features.fill(0);
        online.predict(p,features);
        if(mode==Count) { out=p[6]; return; }
        if(m==8) net.next(x,t%64,p[7]);
        if(mode==Fixed) {
            for(int i=0;i<m;++i) weights[i]=gate[i][0];
        } else {
            for(int i=0;i<7;++i) features[14+i]=recent[i];
            if(m==8) {
                features[21]=recent[7];
                float peak=0, dot=0, norm=0;
                for(int j=0;j<256;++j) {
                    peak=max(peak,p[7][j]);
                    dot+=p[7][j]*p[6][j];
                    norm+=p[7][j]*p[7][j];
                }
                features[22]=peak;
                features[23]=dot;
                features[24]=norm;
            }
            float peak=-numeric_limits<float>::infinity();
            for(int i=0;i<m;++i) {
                float z=0;
                for(int j=0;j<25;++j) z+=gate[i][j]*features[j];
                weights[i]=z;
                peak=max(peak,z);
            }
            float sum=0;
            for(int i=0;i<m;++i) sum+=weights[i]=expf(weights[i]-peak);
            for(int i=0;i<m;++i) weights[i]/=sum;
        }
        out.fill(0);
        for(int i=0;i<m;++i)
            for(int j=0;j<256;++j) out[j]+=weights[i]*p[i][j];
    }
};

void save(ostream &f, const float *p, size_t n) {
    f.write(reinterpret_cast<const char*>(p),n*sizeof(float));
    if(!f) throw runtime_error("Failed write");
}
double run(Model &model,const Memory &pilot,const Bytes &text,Mode mode,const Gate &g,
           ostream *scores=nullptr,ostream *features=nullptr,int reset=0) {
    auto stream=make_unique<Stream>(Stream{model,pilot,{}});
    double check=0;
    Prob p;
    auto start=Clock::now();
    for(int t=0;t<steps;++t) {
        if(reset && t && t%reset==0) stream=make_unique<Stream>(Stream{model,pilot,{}});
        stream->step(text[t],reset ? t%reset : t,mode,g,p);
        int y=text[t+1];
        check+=p[y];
        if(scores || features) {
            double sum=0;
            for(float v:p) {
                if(!isfinite(v) || v<0) throw runtime_error("Bad distribution");
                sum+=v;
            }
            if(abs(sum-1)>1e-4 || !(p[y]>0)) throw runtime_error("Normalization");
            if(scores) save(*scores,&p[y],1);
            if(features) {
                save(*features,stream->features.data(),25);
                for(auto &q:stream->p) save(*features,&q[y],1);
            }
        }
    }
    double ns=chrono::duration<double,nano>(Clock::now()-start).count()/steps;
    if(!(check>0)) throw runtime_error("Checksum");
    return ns;
}

#ifndef GATE_LIBRARY
int main(int argc,char **argv) try {
    if(argc!=3) throw runtime_error("Expected folder and action");
    string root=string(argv[1])+"/", action=argv[2];
    auto corpus=read_bytes(root+"corpus.txt");
    Memory pilot(Bytes(corpus.begin(),corpus.begin()+corpus.size()*9/10));
    ofstream times;
    if(action=="evaluate") {
        times.open(root+"timing.csv");
        times<<"seed,doc,round,position,mode,ns_per_byte\n"<<setprecision(12);
    }
    for(int seed:{17,41}) {
        string prefix=root+to_string(seed)+"_";
        ifstream file(prefix+"small.bin",ios::binary);
        Model net(0,file);
        array<Gate,Modes> gates{};
        if(action=="fit") {
            for(string label:{"alice","python"}) {
                auto data=read_bytes(root+label+".sample");
                if(data.size()!=steps+1) throw runtime_error("Size");
                ofstream f(prefix+label+".train",ios::binary);
                run(net,pilot,data,Learned,gates[Learned],nullptr,&f);
            }
            continue;
        }
        for(auto m:{Fixed,Learned,MemoryOnly}) {
            ifstream f(prefix+names[m]+".weights",ios::binary);
            for(auto &row:gates[m]) read_values(f,row.data(),row.size());
        }
        if(action!="evaluate") throw runtime_error("Action");
        for(auto label:docs) {
            auto data=read_bytes(root+label+".sample");
            if(data.size()!=steps+1) throw runtime_error("Size");
            string base=prefix+label+"_";
            for(int i=0;i<Modes;++i) {
                ofstream p(base+names[i]+".prob",ios::binary), features;
                if(i==Learned) features.open(base+"input.f32",ios::binary);
                run(net,pilot,data,Mode(i),gates[i],&p,i==Learned ? &features : nullptr);
            }
            for(auto m:{Count,Learned,MemoryOnly}) {
                ofstream p(base+names[m]+"64.prob",ios::binary);
                run(net,pilot,data,m,gates[m],&p,nullptr,64);
            }
            const int order[]={0,1,5,2,4,3};
            for(int r=0;r<Modes;++r) for(int j=0;j<Modes;++j) {
                int i=(r+order[j])%Modes;
                double time=run(net,pilot,data,Mode(i),gates[i]);
                times<<seed<<','<<label<<','<<r<<','<<j<<','<<names[i]<<','<<time<<endl;
            }
            cout<<seed<<" "<<label<<endl;
        }
    }
    return action=="evaluate" && !times ? 1 : 0;
} catch(const exception &e) {
    cerr<<e.what()<<endl;
    return 1;
}
#endif
