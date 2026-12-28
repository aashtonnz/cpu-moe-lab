// One exact key and one unrelated target symbol. No training on these strings.
#define GATE_LIBRARY
#include "online.cpp"

int main(int argc,char **argv) try {
    if(argc!=3) throw runtime_error("Need result directory");
    string root=string(argv[1])+"/";
    string label=argv[2];
    ofstream f(root+label+".csv");
    f<<"seed,trial,mode,reset,target,guess,probability\n"<<setprecision(10);
    Memory unused(Bytes{});
    Bytes data=read_bytes(root+label+".sample");
    if(data.size()!=256*321) throw runtime_error("Wrong retrieval input");
    for(int seed:{17,41}) {
        string prefix=root+to_string(seed)+"_";
        ifstream file(prefix+"small.bin",ios::binary);
        Model net(0,file);
        for(auto mode:{Count,MemoryOnly,Learned,Neural}) {
            Gate g{};
            if(mode==MemoryOnly || mode==Learned) {
                ifstream in(prefix+names[mode]+".weights",ios::binary);
                for(auto &row:g) read_values(in,row.data(),row.size());
            }
            for(int trial=0;trial<256;++trial) {
                auto x=data.begin()+321*trial;
                if(search(x,x+57,x+313,x+321)==x+57) throw runtime_error("Invalid key");
                for(int reset:{0,64}) {
                    // For the cold control, only the final block can affect the prediction.
                    Stream s{net,unused,{}};
                    Prob p;
                    int start=reset ? 256 : 0;
                    for(int j=start;j<320;++j) s.step(x[j],j-start,mode,g,p);
                    int guess=max_element(p.begin(),p.end())-p.begin();
                    f<<seed<<','<<trial<<','<<names[mode]<<','<<reset<<','<<int(x[320])<<','
                     <<guess<<','<<p[x[320]]<<'\n';
                }
            }
        }
    }
    return f ? 0 : 1;
} catch(const exception &e) {
    cerr<<e.what()<<endl;
    return 1;
}
