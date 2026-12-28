// Offline replay with the prior continuous model. No conditional routing in this pass.
#define GATE_LIBRARY
#include "../gate/online.cpp"
int main(int argc,char **argv) try {
    if(argc!=4) throw runtime_error("Need folder, seed and document");
    string root=string(argv[1])+"/", prefix=root+argv[2]+"_", label=argv[3];
    auto data=read_bytes(root+label+".sample");
    data.resize(steps+1); // Original pilot expects a longer file. Ignore the padded suffix.
    ifstream f(prefix+"small.bin",ios::binary);
    Model model(0,f);
    Gate gate{};
    ifstream weights(prefix+"learned.weights",ios::binary);
    for(auto &row:gate) read_values(weights,row.data(),row.size());
    Memory unused(Bytes{});
    ofstream features(prefix+label+".f32",ios::binary);
    run(model,unused,data,Learned,gate,nullptr,&features);
    return features ? 0 : 1;
} catch(const exception &e) {
    cerr<<e.what()<<endl;
    return 1;
}
