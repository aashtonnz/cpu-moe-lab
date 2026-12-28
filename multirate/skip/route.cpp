// Use the same six memory orders and the pilot GRU, with a decision every 64 inputs.
#define GATE_LIBRARY
#include "../gate/online.cpp"
using namespace std;
constexpr int length=16384, block=64, width=26;
const string files[]={"moby","jane","treasure","emma","django","click","pandas","rich"};
const string policies[]={"full","local","alternate","early","budget","threshold"};
using X=array<double,width>;

struct Rules {
    X gain{}, resume{};
    double cutoff, spread;
    Gate full{}, local{};
    explicit Rules(const string &prefix) {
        ifstream in(prefix+"rule.txt");
        for(auto &v:gain) in>>v;
        for(auto &v:resume) in>>v;
        if(!(in>>cutoff>>spread)) throw runtime_error("Invalid rule");
        for(auto m:{Learned,MemoryOnly}) {
            ifstream f(prefix+names[m]+".weights",ios::binary);
            for(auto &row:(m==Learned ? full : local)) read_values(f,row.data(),row.size());
        }
    }
};

double dot(const X &a,const X &b) {
    double v=0;
    for(int j=0;j<width;++j) v+=a[j]*b[j];
    return v;
}

struct Decision {
    const Rules &rule;
    int policy;
    int used=0;
    bool active=false;
    X x{};
    double gain=0;
    bool choose(int i,int blocks) {
        if(policy==0) return true;
        if(policy==1) return false;
        if(policy==2) return i%2==0;
        if(policy==3) return i<blocks/2;
        if(i==0) return true;
        gain=dot(rule.gain,x);
        if(policy==5) return gain>rule.cutoff;
        int left=blocks/2-used;
        if(!left) return false;
        if(left==blocks-i) return true;
        // Raise the threshold when ahead of the budget. The final cap is exact.
        double pressure=(used-i*0.5)/max(1.0,blocks/16.0);
        return gain>rule.cutoff+pressure*rule.spread;
    }
    void start(Stream &s,int i,int blocks,int t) {
        bool next=choose(i,blocks);
        if(next && !active && t) {
            // The network has no valid probability for the latest byte. Supply
            // the predicted running loss directly through the old-state term.
            s.recent[7]=clamp(dot(rule.resume,x),0.0,20.0)*(32.0/31.0);
            s.p[7].fill(1);
        }
        active=next;
        used+=active;
        x.fill(0);
        x[0]=1;
    }
    void observe(const Stream &s,uint8_t byte,int t) {
        if(policy<2) return;
        for(int j=1;j<=20;++j) x[j]+=s.features[j]/double(block);
        x[21]+=((byte>='a' && byte<='z') || (byte>='A' && byte<='Z'))/double(block);
        x[22]+=(byte==' ' || byte=='\t' || byte=='\n' || byte=='\r')/double(block);
        x[23]+=(byte>='0' && byte<='9')/double(block);
        x[24]+=(byte>=128)/double(block);
        if(t%block==block-1) x[25]=1/sqrt(double(t+1)/block);
    }
};

struct Session {
    Stream s;
    Decision pick;
    int t=0;
    Session(Model &net,const Memory &unused,const Rules &rule,int mode):
        s{net,unused,{}},pick{rule,mode} {}
    void step(uint8_t x,Prob &p) {
        auto &r=pick.rule;
        s.step(x,t,pick.active ? Learned : MemoryOnly,pick.active ? r.full : r.local,p);
        pick.observe(s,x,t++);
    }
    double replay(const Bytes &data,int n,ostream *out=nullptr,ostream *route=nullptr) {
        Prob p;
        double checksum=0;
        auto start=Clock::now();
        for(int b=0;b<n/block;++b) {
            pick.start(s,b,n/block,t);
            for(int i=0;i<block;++i) {
                uint8_t input=data[t];
                step(input,p);
                float value=p[data[t]];
                checksum+=value;
                if(out) {
                    double sum=0;
                    for(float v:p) { if(!(v>=0)) throw runtime_error("Invalid output"); sum+=v; }
                    if(abs(sum-1)>1e-4 || !(value>0)) throw runtime_error("Normalization");
                    save(*out,&value,1);
                }
            }
            if(route) *route<<b<<','<<pick.active<<','<<pick.gain<<'\n';
        }
        double ns=chrono::duration<double,nano>(Clock::now()-start).count()/n;
        if(!(checksum>0)) throw runtime_error("Invalid checksum");
        return ns;
    }
    double generate(uint8_t x,unsigned seed,ostream &out,string &mask) {
        Prob p;
        mt19937 rng(seed);
        array<uint8_t,512> y{};
        pick.used=0; // Preserve document history and reset the block allowance.
        auto start=Clock::now();
        for(int i=0;i<512;++i) {
            if(i%block==0) {
                pick.start(s,i/block,8,t);
                mask+=pick.active?'1':'0';
            }
            step(x,p);
            double sum=0;
            for(auto v:p) sum+=v;
            double u=(rng()+0.5)*sum/4294967296.;
            int j=0;
            while(j<255 && (u-=p[j])>=0) ++j;
            y[i]=x=uint8_t(j);
        }
        double ns=chrono::duration<double,nano>(Clock::now()-start).count()/512;
        out.write(reinterpret_cast<const char*>(y.data()),512);
        return ns;
    }
};

int main(int argc,char **argv) try {
    if(argc!=2) throw runtime_error("Expected result directory");
    string root=string(argv[1])+"/";
    ofstream timing(root+"timing.csv"), gen(root+"generation.csv");
    timing<<"seed,doc,round,position,mode,ns_per_byte\n"<<setprecision(12);
    gen<<"seed,doc,trial,mode,mask,ns_per_byte\n"<<setprecision(12);
    Memory unused(Bytes{});
    for(int seed:{17,41}) {
        string prefix=root+to_string(seed)+"_";
        ifstream f(prefix+"small.bin",ios::binary);
        Model model(0,f);
        Rules rules(prefix);
        for(auto label:files) {
            auto data=read_bytes(root+label+".sample");
            if(data.size()!=length+1) throw runtime_error("Stream size");
            string base=prefix+label+"_";
            auto fresh=[&](int m){return make_unique<Session>(model,unused,rules,m);};
            for(int m=0;m<6;++m) {
                ofstream out(base+policies[m]+".prob",ios::binary), log(base+policies[m]+".route");
                log<<setprecision(15);
                fresh(m)->replay(data,length,&out,&log);
            }
            const int order[]={0,1,5,2,4,3};
            for(int r=0;r<6;++r) for(int j=0;j<6;++j) {
                int m=(r+order[j])%6;
                double ns=fresh(m)->replay(data,length);
                timing<<seed<<','<<label<<','<<r<<','<<j<<','<<policies[m]<<','<<ns<<endl;
            }
            for(int trial=0;trial<4;++trial) for(int j=0;j<6;++j) {
                int m=(order[j]+trial)%6;
                auto session=fresh(m);
                session->replay(data,4096);
                ofstream out(base+policies[m]+"_"+to_string(trial)+".generated",ios::binary);
                string mask;
                double ns=session->generate(data[4096],44821+trial,out,mask);
                gen<<seed<<','<<label<<','<<trial<<','<<policies[m]<<','<<mask<<','<<ns<<endl;
            }
            cout<<seed<<" "<<label<<endl;
        }
    }
    return (timing && gen)?0:1;
} catch(const exception &e) {
    cerr<<e.what()<<endl;
    return 1;
}
