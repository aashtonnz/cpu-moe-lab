// Same public API, identical preceding tokens in both schedules. No test answers used for live generation.
#define main original_program
#include "sections.cpp"
#undef main
#include <array>

int main(int argc,char **argv) try{
    if(argc!=2) return 2;
    llama_backend_init();
    Writer w(argv[1],16);
    int i,serial,common;
    while(std::cin>>i>>serial>>common){
        std::vector<Tokens> req(4),ids(4),other(4);
        for(int a=0;a<4;a++){
            int bytes,n;
            if(!(std::cin>>bytes)||std::cin.get()!='\n'||bytes<1||bytes>4096) throw std::runtime_error("bad size");
            std::string p(bytes,' ');
            if(!std::cin.read(p.data(),bytes)) throw std::runtime_error("bad prompt");
            req[a]=w.tokenize(p);
            if(!(std::cin>>n)||n<1||n>80) throw std::runtime_error("bad ids");
            for(int j=0;j<n;j++){
                int y,z;
                if(!(std::cin>>y>>z)||y< -1||y>=w.size||z< -2||z>=w.size||(y==-1&&j+1!=n))
                    throw std::runtime_error("bad token");
                ids[a].push_back(y);
                other[a].push_back(z);
            }
            if(common<1||common>=int(req[a].size())||!std::equal(req[a].begin(),req[a].begin()+common,req[0].begin()))
                throw std::runtime_error("prefix mismatch");
        }
        struct Choice{int a,j,y;float margin;bool available;};
        std::vector<Choice> seen;
        seen.reserve(320);
        int calls=0;
        auto start=Clock::now();
        llama_memory_clear(llama_get_memory(w.ctx.get()),true);
        for(int j=0;j<common;j++) w.add(req[0][j],j,0,4,false);
        w.decode();
        ++calls;
        int width=serial?1:4;
        for(int base=0;base<4;base+=width){
            for(int j=0;j<80;j++){
                std::array<int,4> index{};
                index.fill(-1);
                for(int a=base;a<base+width;a++){
                    if(j>=int(ids[a].size())) continue;
                    int len=req[a].size();
                    if(j==0){
                        for(int u=common;u<len;u++) w.add(req[a][u],u,a,1,u+1==len);
                    }else w.add(ids[a][j-1],len+j-1,a,1,true);
                    index[a]=w.b.n_tokens-1;
                }
                if(!w.b.n_tokens) break;
                w.decode();
                ++calls;
                for(int a=base;a<base+width;a++) if(index[a]>=0){
                    const int row=index[a],y=w.choose(row,false),s=ids[a][j],b=other[a][j];
                    auto scores=llama_get_logits_ith(w.ctx.get(),row);
                    float gap=0;
                    bool available=b!=-2&&b!=s;
                    if(available){
                        auto score=[&](int token){
                            if(token!=-1) return scores[token];
                            float best=-INFINITY;
                            for(auto end:w.stops) best=std::max(best,scores[end]);
                            return best;
                        };
                        gap=score(s)-score(b);
                    }
                    seen.push_back({a,j,y,gap,available});
                }
            }
        }
        auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
        std::cout<<i<<" "<<serial<<" "<<elapsed<<" "<<calls<<" "<<seen.size()<<'\n';
        for(auto v:seen) std::cout<<v.a<<" "<<v.j<<" "<<v.y<<" "<<std::setprecision(10)<<v.margin<<" "<<v.available<<'\n';
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
