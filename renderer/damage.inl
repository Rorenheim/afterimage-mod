// Fire, breaking, repair and explosions for HD models. Included by models.cpp inside namespace mdl.
// The engine keeps its own low-poly break-up (FragMesh) and physics; every HD piece follows the original triangle it covers.
static bool testing;
struct V3{float x,y,z;};
static inline V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static inline V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static inline V3 operator*(V3 a,float k){return{a.x*k,a.y*k,a.z*k};}
static inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V3 Pt(const Mat&m,V3 p){return{m.m[0]*p.x+m.m[3]*p.y+m.m[6]*p.z+m.m[9],m.m[1]*p.x+m.m[4]*p.y+m.m[7]*p.z+m.m[10],m.m[2]*p.x+m.m[5]*p.y+m.m[8]*p.z+m.m[11]};}
static V3 Cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
struct Tri{V3 v[3];};
static V3 Near(const Tri&t,V3 p){V3 a=t.v[0],b=t.v[1],c=t.v[2],ab=b-a,ac=c-a,ap=p-a;float d1=dot(ab,ap),d2=dot(ac,ap);if(d1<=0&&d2<=0)return a;V3 bp=p-b;float d3=dot(ab,bp),d4=dot(ac,bp);if(d3>=0&&d4<=d3)return b;float vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0)return a+ab*(d1/(d1-d3));
  V3 cp=p-c;float d5=dot(ab,cp),d6=dot(ac,cp);if(d6>=0&&d5<=d6)return c;float vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0)return a+ac*(d2/(d2-d6));float va=d3*d6-d5*d4;if(va<=0&&d4-d3>=0&&d5-d6>=0)return b+(c-b)*((d4-d3)/((d4-d3)+(d5-d6)));float s=va+vb+vc;if(fabsf(s)<1e-20f)return a;return a+ab*(vb/s)+ac*(vc/s);}
struct FTri{int group;struct{V3 p;float u,v;}v[3];int nb[3],f4c,level,start;};static_assert(sizeof(FTri)==0x58);
struct FPrim{void*mat;int n;int sub,prim;FTri*t;};
struct FragM{void*hit;int np,nt;FPrim**p;u32 col,spec;float left;int snow,nosnow,keep;};static_assert(sizeof(FragM)==0x28);

// CPU side of a model: which small part (beam, stone, shingle, or a chunk of a big surface) each triangle belongs to
struct Parts{std::vector<u32> of;std::vector<V3> cen,anchor;};
struct Cpu{std::vector<V3> v;std::vector<u32> ix;std::vector<Parts> lod;std::vector<Tri> low;};
static std::map<int,std::unique_ptr<Cpu>> cpus;
static Cpu*GetCpu(int id,Model&M,u8*o){auto&s=cpus[id];if(s)return s->v.empty()?nullptr:s.get();s=std::make_unique<Cpu>();Cpu&C=*s;DWORD t0=GetTickCount();
  char n[64];sprintf(n,"Data\\HD\\models\\%d.hdm",id);FILE*f=fopen(n,"rb");Head k;if(!f)return nullptr;if(fread(&k,sizeof k,1,f)!=1||memcmp(k.m,"BWM1",4)){fclose(f);return nullptr;}
  for(u32 l=0;l<k.nl;l++){float px;u32 nr;fread(&px,4,1,f);fread(&nr,4,1,f);fseek(f,nr*sizeof(Range),SEEK_CUR);}std::vector<u8> b(k.nv*24);C.ix.resize(k.ni);bool ok=fread(b.data(),24,k.nv,f)==k.nv&&fread(C.ix.data(),4,k.ni,f)==k.ni;fclose(f);if(!ok)return nullptr;
  // the original shape, in model space, taken from the engine's own break-up mesh
  const Mat W=*(Mat*)(o+0x14),I=Inv(W);alignas(8) FragM fm={};((void(__thiscall*)(void*,void*))0x7F6F00)(&fm,o);for(int i=0;i<fm.np;i++)for(int j=0;j<fm.p[i]->n;j++){Tri t;for(int q=0;q<3;q++)t.v[q]=Pt(I,fm.p[i]->t[j].v[q].p);C.low.push_back(t);}((void(__thiscall*)(void*))0x7F70E0)(&fm);if(C.low.empty())return nullptr;
  C.v.resize(k.nv);for(u32 i=0;i<k.nv;i++)memcpy(&C.v[i],&b[i*24],12);
  // weld by position, then join triangles that share a vertex
  std::unordered_map<u64,u32> cell;std::vector<u32> w(k.nv),up(k.nv);for(u32 i=0;i<k.nv;i++){up[i]=i;auto q=[](float x){return(u64)((i64)lroundf(x*500)&0x1fffff);};w[i]=cell.emplace(q(C.v[i].x)|q(C.v[i].y)<<21|q(C.v[i].z)<<42,i).first->second;}
  auto root=[&](u32 a){while(up[a]!=a)a=up[a]=up[up[a]];return a;};for(u32 i=0;i<k.ni;i+=3){u32 a=root(w[C.ix[i]]);for(int q=1;q<3;q++)up[root(w[C.ix[i+q]])]=a;}
  float sc=std::max(.01f,sqrtf(W.m[3]*W.m[3]+W.m[4]*W.m[4]+W.m[5]*W.m[5]));
  for(auto&L:M.lod){Parts P;P.of.assign(k.ni/3,~0u);struct Box{V3 a{1e9f,1e9f,1e9f},b{-1e9f,-1e9f,-1e9f};};std::unordered_map<u32,Box> box;
    auto each=[&](auto fn){for(auto&r:L.r)for(u32 i=r.start;i<r.start+r.count;i+=3)fn(i/3,root(w[C.ix[i]]));};
    each([&](u32 t,u32 c){Box&B=box[c];for(int q=0;q<3;q++){V3 p=C.v[C.ix[t*3+q]];B.a={std::min(B.a.x,p.x),std::min(B.a.y,p.y),std::min(B.a.z,p.z)};B.b={std::max(B.b.x,p.x),std::max(B.b.y,p.y),std::max(B.b.z,p.z)};}});
    std::map<std::array<int,4>,u32> ids;std::vector<float> cnt;each([&](u32 t,u32 c){V3 d=box[c].b-box[c].a;std::array<int,4> key={(int)c,0,0,0};V3 m=(C.v[C.ix[t*3]]+C.v[C.ix[t*3+1]]+C.v[C.ix[t*3+2]])*(1/3.f);
      if(sqrtf(dot(d,d))*sc>1.7f){float z=.55f/sc;key[1]=(int)floorf(m.x/z)+1000;key[2]=(int)floorf(m.y/z)+1000;key[3]=(int)floorf(m.z/z)+1000;}
      auto e=ids.emplace(key,(u32)P.cen.size());if(e.second){P.cen.push_back({});cnt.push_back(0);}u32 i=e.first->second;P.of[t]=i;P.cen[i]=P.cen[i]+m;cnt[i]++;});
    P.anchor.resize(P.cen.size());for(size_t i=0;i<P.cen.size();i++){P.cen[i]=P.cen[i]*(1/cnt[i]);float bd=1e18f;for(auto&t:C.low){V3 q=Near(t,P.cen[i]),e=q-P.cen[i];float d=dot(e,e);if(d<bd){bd=d;P.anchor[i]=q;}}}C.lod.push_back(std::move(P));}
  Log("breakable %d: %u original triangles, %u parts, %u ms",id,(u32)C.low.size(),(u32)C.lod[0].cen.size(),GetTickCount()-t0);return s.get();}

struct Sub{Com<ID3D11Buffer> ib;Lod L;bool built=false;};
static void MakeSub(Sub&S,Cpu&C,Model&M,int l,const std::vector<u8>&keep,float big=1e9f){S.built=true;S.ib=Com<ID3D11Buffer>();S.L.r.clear();std::vector<u32> ix;const Parts&P=C.lod[l];
  for(auto&r:M.lod[l].r){Range q=r;q.start=ix.size();for(u32 i=r.start;i<r.start+r.count;i+=3)if(keep[P.of[i/3]]){if(big<1e8f){V3 n=Cross(C.v[C.ix[i+1]]-C.v[C.ix[i]],C.v[C.ix[i+2]]-C.v[C.ix[i]]);if(dot(n,n)>big*big*4)continue;}ix.push_back(C.ix[i]);ix.push_back(C.ix[i+1]);ix.push_back(C.ix[i+2]);}q.count=ix.size()-q.start;if(q.count)S.L.r.push_back(q);}
  if(ix.empty())return;D3D11_BUFFER_DESC d={(u32)ix.size()*4,D3D11_USAGE_IMMUTABLE,D3D11_BIND_INDEX_BUFFER,0,0,0};D3D11_SUBRESOURCE_DATA s={ix.data(),0,0};if(FAILED(gpu::dev->CreateBuffer(&d,&s,S.ib.put())))S.L.r.clear();}
static int PickLod(Model&M,const Mat&W){const Mat&C=E_W2CLIP;const float*m=W.m;float sc=sqrtf(m[3]*m[3]+m[4]*m[4]+m[5]*m[5]),lx=sqrtf(C.m[0]*C.m[0]+C.m[3]*C.m[3]+C.m[6]*C.m[6]),z=C.m[2]*m[9]+C.m[5]*m[10]+C.m[8]*m[11]+C.m[11];float px=M.rad*sc*lx/std::max(z,.1f)*gpu::W*.5f;for(size_t l=0;l<M.lod.size();l++)if(px>=M.lod[l].px)return l;return M.lod.size()-1;}

// a primitive split into triangles still in their place (HD) and moved ones (original look); a saved game joins both kinds
struct Split{u64 st=0;std::vector<FTri> in,out;FPrim a,b;};
struct Broken{int id=-1;float ch=0,dy=1e9f;bool main=false;Mat m0;V3 org{};u64 hash=0;std::vector<Sub> sub;DWORD used=0;std::vector<Tri> tri;std::map<FPrim*,Split> fits;Mat turn={{1,0,0,0,1,0,0,0,1,0,0,0}};};
static V3 Unit(V3 a){float n=sqrtf(dot(a,a));return n>1e-9f?a*(1/n):V3{0,1,0};}
static Mat Frame(const Tri&t){V3 x=Unit(t.v[1]-t.v[0]),n=Unit(Cross(x,t.v[2]-t.v[0])),y=Cross(n,x);return Mat{{x.x,x.y,x.z,y.x,y.y,y.z,n.x,n.y,n.z,t.v[0].x,t.v[0].y,t.v[0].z}};}
static void List(const FragM*F,std::vector<Tri>&o){o.clear();for(int i=0;i<F->np;i++)for(int j=0;j<F->p[i]->n;j++){Tri t;for(int q=0;q<3;q++)t.v[q]=F->p[i]->t[j].v[q].p;o.push_back(t);}}
static std::map<void*,Broken> broken;
static bool RealObject(u8*o){return o&&!IsBadReadPtr(o,0x80)&&*(u32*)o>=0x8A9000&&*(u32*)o<0x9D0000&&MeshId(*(void**)(o+0x7c))>=0;}
static u64 State(const FragM*F){u64 h=1469598103934665603ull;auto a=[&](u32 v){h=(h^v)*1099511628211ull;};a(F->np);for(int i=0;i<F->np;i++){const FPrim*p=F->p[i];a(p->n);for(int j=0;j<p->n;j++){a(p->t[j].level);a(*(u32*)&p->t[j].v[0].p.x);a(*(u32*)&p->t[j].v[1].p.y);a(*(u32*)&p->t[j].v[2].p.z);}}return h;}
// colour of the light where it stands, as the engine tints whole buildings
static u32 Lit(V3 p,u32 c){u32 a=~0u,b=0;((void(__cdecl*)(V3*,u32*,u32*))0x801C90)(&p,&a,&b);u32 r=0xff000000;for(int k=0;k<24;k+=8)r|=((a>>k&255)*(c>>k&255)/255)<<k;return r;}
typedef void(__fastcall*FnF)(FragM*,int,Mat*,V3*);static FnF oF;
// big pieces that land are welded back into their house by the engine, so pieces are also remembered by their primitive
struct Landed{Broken b;float len[3];int n;};static std::map<FPrim*,Landed> landed;
static void Edges(const FPrim*p,float*o){for(int k=0;k<3;k++){V3 d=p->t[0].v[k].p-p->t[0].v[(k+1)%3].p;o[k]=sqrtf(dot(d,d));}}
static Landed*WasPiece(FPrim*p){auto i=landed.find(p);if(i==landed.end())return nullptr;float e[3];if(!p->n||p->n!=i->second.n)return nullptr;Edges(p,e);for(int k=0;k<3;k++)if(fabsf(e[k]-i->second.len[k])>.02f)return nullptr;return &i->second;}
static bool DrawPiece(Broken&B,Model&M,Cpu&C,const FragM*F,const Mat*mt,const V3*pos,u32 col,void*who){
  u64 h=State(F);if(h!=B.hash){std::vector<Tri> now;List(F,now);
    if(!B.main&&B.hash&&now.size()==B.tri.size()){size_t k=0;float ka=-1;for(size_t i=0;i<now.size();i++){V3 c=Cross(B.tri[i].v[1]-B.tri[i].v[0],B.tri[i].v[2]-B.tri[i].v[0]);float a=dot(c,c);if(a>ka)ka=a,k=i;}B.turn=Mul(Inv(Frame(B.tri[k])),Frame(now[k]));} // landed: same pieces, turned
    else{B.tri=now;B.sub.clear();B.sub.resize(M.lod.size());}B.hash=h;}
  Mat W=B.m0;if(!B.main){W.m[9]-=B.org.x;W.m[10]-=B.org.y;W.m[11]-=B.org.z;W=Mul(W,B.turn);if(mt)W=Mul(W,*mt);else if(pos){W.m[9]+=pos->x;W.m[10]+=pos->y;W.m[11]+=pos->z;}}
  int l=PickLod(M,W);Sub&S=B.sub[l];
  if(!S.built){struct T{Tri t;V3 a,b;};std::vector<T> cur;const float e=.05f;for(auto&q0:B.tri){T t;t.t=q0;V3*v=t.t.v;t.a={std::min({v[0].x,v[1].x,v[2].x})-e,std::min({v[0].y,v[1].y,v[2].y})-e,std::min({v[0].z,v[1].z,v[2].z})-e};t.b={std::max({v[0].x,v[1].x,v[2].x})+e,std::max({v[0].y,v[1].y,v[2].y})+e,std::max({v[0].z,v[1].z,v[2].z})+e};cur.push_back(t);}
    const Parts&P=C.lod[l];std::vector<u8> keep(P.cen.size());for(size_t i=0;i<keep.size();i++){V3 q=Pt(B.m0,P.anchor[i])-B.org;for(auto&t:cur)if(q.x>=t.a.x&&q.x<=t.b.x&&q.y>=t.a.y&&q.y<=t.b.y&&q.z>=t.a.z&&q.z<=t.b.z){V3 d=Near(t.t,q)-q;if(dot(d,d)<e*e){keep[i]=1;break;}}}MakeSub(S,C,M,l,keep);}
  B.used=GetTickCount();if(!S.ib)return true; // too small for any HD part
  V3 mid=Pt(W,{0,M.cy,0});u8 fo[0x80]={};*(int*)(fo+0xc)=-1;*(Mat*)(fo+0x14)=W;*(u32*)(fo+0x4c)=Lit(mid,col);*(u32*)(fo+0x50)=F->spec;*(int*)(fo+0x58)=F->nosnow?0:F->snow;if(who&&B.main)*(u32*)(fo+0x54)=*(u32*)((u8*)who+0x54);Fx x;x.ib=S.ib;x.who=who;x.ch=B.ch;fx=&x;Emit(M,fo,&S.L,nullptr);fx=nullptr;return true;}
static bool DrawBroken(FragM*F,Mat*mt,V3*pos){if(!eng::hd||!eng::ok||!gpu::dev||eng::scene!=SC_NONE)return false;LK;if(!loaded)LoadAll();
  auto it=broken.find(F);u8*o=nullptr;if(!mt&&pos){o=(u8*)pos-0x38;if(!RealObject(o))o=nullptr;}
  if(it==broken.end()||(it->second.main&&o&&it->second.id!=MeshId(*(void**)(o+0x7c)))){if(!o)return false;Broken B;B.id=MeshId(*(void**)(o+0x7c));B.main=true;it=broken.insert_or_assign(F,std::move(B)).first;}
  Broken&B=it->second;auto mi=models.find(B.id);if(mi==models.end()||!mi->second->inv.empty())return false;Model&M=*mi->second;
  if(!B.main){auto c=cpus.find(B.id);if(c==cpus.end()||c->second->v.empty())return false;return DrawPiece(B,M,*c->second,F,mt,pos,F->col,nullptr);}
  if(!o)return false;B.m0=*(Mat*)(o+0x14);Cpu*C=GetCpu(B.id,M,o);if(!C)return false;
  // a loaded game can seat the house a little higher or lower than its saved pieces
  if(B.dy>1e8f){std::vector<V3> v;for(int i=0;i<F->np;i++)for(int k=0;k<F->p[i]->n;k+=1+F->p[i]->n/12)for(int z=0;z<3;z++)v.push_back(F->p[i]->t[k].v[z].p);std::vector<Tri> w;for(auto&t:C->low){Tri u;for(int z=0;z<3;z++)u.v[z]=Pt(B.m0,t.v[z]);w.push_back(u);}
    size_t best=0;for(int k=0;k<41;k++){float d0=((k+1)/2)*.04f*(k&1?1:-1);size_t n=0;for(auto&c:v){V3 c0=c;c0.y-=d0;for(auto&t:w){V3 d=Near(t,c0)-c0;if(dot(d,d)<.0016f){n++;break;}}}if(n>best+(best?v.size()/20:0)){best=n;B.dy=d0;}}if(B.dy>1e8f)B.dy=0;if(testing&&B.dy)Log("damaged %d sits %.2f from its pieces",B.id,B.dy);}
  B.m0.m[10]+=B.dy;
  // standing part, landed pieces, and pieces broken again after landing (those keep the original look)
  std::vector<FPrim*> own,odd;for(int i=0;i<F->np;i++){FPrim*p=F->p[i];if(!p->n)continue;FragM one=*F;one.np=1;one.p=&p;if(Landed*L=WasPiece(p)){DrawPiece(L->b,M,*C,&one,nullptr,nullptr,F->col,o);continue;}
    Split&q=B.fits[p];u64 st=State(&one)|1;if(q.st!=st){q.st=st;q.in.clear();q.out.clear();for(int k=0;k<p->n;k++){V3 mid{};bool ok=true;auto on=[&](V3 c){for(auto&t:C->low){Tri w;for(int z=0;z<3;z++)w.v[z]=Pt(B.m0,t.v[z]);V3 d=Near(w,c)-c;if(dot(d,d)<.015f)return true;}return false;};
      for(int z=0;z<3&&ok;z++){mid=mid+p->t[k].v[z].p*(1/3.f);ok=on(p->t[k].v[z].p);}if(ok)ok=on(mid);(ok?q.in:q.out).push_back(p->t[k]);}}
    if(q.out.empty())own.push_back(p);else if(q.in.empty())odd.push_back(p);else{q.a=q.b=*p;q.a.t=q.in.data();q.a.n=q.in.size();q.b.t=q.out.data();q.b.n=q.out.size();own.push_back(&q.a);odd.push_back(&q.b);}}
  FragM f=*F;if(!odd.empty()){f.np=odd.size();f.p=odd.data();oF(&f,0,mt,pos);}f=*F;f.np=own.size();f.p=own.data();return DrawPiece(B,M,*C,&f,nullptr,nullptr,F->col,o);}
static void __fastcall hF(FragM*F,int e,Mat*mt,V3*pos){if(!DrawBroken(F,mt,pos))oF(F,e,mt,pos);}
static void(__fastcall*oFD)(void*);static void __fastcall hFD(void*F){{LK;broken.erase(F);FragM*f=(FragM*)F;for(int i=0;i<f->np;i++)landed.erase(f->p[i]);}oFD(F);}
typedef void*(__cdecl*FnFC)(int*,FragM*,void*,u8*);static FnFC oFC;
static void*__cdecl hFC(int*at,FragM*F,void*pl,u8*ob){void*r=oFC(at,F,pl,ob);LK;if(ob&&gpu::dev&&loaded){u8*o=*(u8**)(ob+0x40);if(RealObject(o)){Broken B;B.id=MeshId(*(void**)(o+0x7c));B.ch=Charred(o);B.m0=*(Mat*)(o+0x14);const float k=10.f/65536;B.org={at[0]*k,((float*)at)[2]+((float(__fastcall*)(const void*))0x803090)(at),at[1]*k};
    auto mi=models.find(B.id);if(mi!=models.end()&&mi->second->inv.empty()&&GetCpu(B.id,*mi->second,o)){B.used=GetTickCount();if(F->np==1&&F->p[0]->n){Landed L;L.b.id=B.id;L.b.ch=B.ch;L.b.m0=B.m0;L.b.org=B.org;L.n=F->p[0]->n;Edges(F->p[0],L.len);List(F,L.b.tri);L.b.sub.resize(mi->second->lod.size());L.b.hash=State(F);landed[F->p[0]]=std::move(L);}broken[F]=std::move(B);if(testing)Log("fragment of %d: %d triangles at %.1f %.1f %.1f",MeshId(*(void**)(o+0x7c)),F->np?F->p[0]->n:0,at[0]*k,0.f,at[1]*k);}}}return r;}

// ---- fire: remember how burnt each object is while the engine works out its colours
struct Burn{float c;DWORD t;};static std::map<void*,Burn> burning;
extern "C" __attribute__((used)) void __cdecl BurnNote(u8*fe){u8*ob=*(u8**)(fe+0x1c);if(!ob||IsBadReadPtr(ob,0x44))return;void*o=*(void**)(ob+0x40);if(o){LK;burning[o]={std::clamp(*(float*)(fe+0x34),0.f,1.f),GetTickCount()};static DWORD tt;if(testing&&GetTickCount()-tt>1500){tt=GetTickCount();Log("fire on %p: burnt %.2f temp %.1f spec %08x col %08x",o,*(float*)(fe+0x34),*(float*)(fe+0x14),*(u32*)((u8*)o+0x50),*(u32*)((u8*)o+0x4c));}}}
extern "C" __attribute__((used)) void*oBurn=nullptr;
__attribute__((naked)) static void hBurn(){asm("pushal\n pushl %ecx\n call _BurnNote\n addl $4,%esp\n popal\n jmp *_oBurn");}

// ---- repair and building work: HD walls up to the built height, the engine adds its scaffold
typedef void(__fastcall*FnB)(u8*,int,float);static FnB oB;
static void __fastcall hB(u8*o,int e,float built){if(cit::Draw(o,built))return;int id=MeshId(*(void**)(o+0x7c));bool ok=false,own=false;if(eng::hd&&eng::ok&&gpu::dev&&eng::scene==SC_NONE){LK;if(!loaded)LoadAll();auto it=models.find(id);if(it!=models.end()&&it->second->inv.empty()){Model&M=*it->second;const Mat&W=*(Mat*)(o+0x14);
    float tall=0,b=std::clamp(built,0.f,1.f);const Mat&C=E_W2CLIP;float z=C.m[2]*W.m[9]+C.m[5]*W.m[10]+C.m[8]*W.m[11]+C.m[11];ok=true;int st=10;while(st&&!stages.count(id+1000*st))st--;own=st>0;float sc=sqrtf(W.m[3]*W.m[3]+W.m[4]*W.m[4]+W.m[5]*W.m[5]);if(z>-M.rad*sc*2){Fx x;x.who=o;x.clipY=W.m[10]+(M.cy+M.rad)*1.02f*sqrtf(W.m[3]*W.m[3]+W.m[4]*W.m[4]+W.m[5]*W.m[5])*b;
      // same height as the original walls reach
      if(Cpu*c=GetCpu(id,M,o)){float top=-1e9f;for(auto&t:c->low)for(auto&v:t.v)top=std::max(top,v.y);for(auto&v:c->v)top=std::max(top,v.y);tall=top*sc;x.clipY=W.m[10]+tall*b+(b>=1?1.f:0.f);}
      int l=PickLod(M,W);if(b>0){fx=&x;Emit(M,o,&M.lod[l],nullptr);fx=nullptr;}
      // scaffold: comes out of the ground during the first fifth, is taken down from the top during the last
      if(Model*sp=own?Stage(id,st):nullptr){Model&S=*sp;if(!tall)tall=(M.cy+M.rad)*sc;u8 fo[0x80];memcpy(fo,o,0x80);Fx y;y.who=o;if(b<.2f)((Mat*)(fo+0x14))->m[10]-=(1-b/.2f)*tall;else if(b>.8f)y.clipY=W.m[10]+(1-(b-.8f)/.2f)*tall*1.1f-.1f;fx=&y;Emit(S,fo,&S.lod[std::min<size_t>(l,S.lod.size()-1)],nullptr);fx=nullptr;}
      *(u32*)(o+4)&=~0x80u;}}}
  if(!ok)return oB(o,e,built);if(own)return;u8*mesh=*(u8**)(o+0x7c);u32 n=*(u32*)(mesh+0xC);u32**s=*(u32***)(mesh+0x10);u32 sv[64];if(n>64)n=64;for(u32 i=0;i<n;i++){sv[i]=*s[i];if(!(sv[i]>>4&63))*s[i]&=0x1fffffff;}oB(o,e,built);for(u32 i=0;i<n;i++)*s[i]=sv[i];}

// ---- explosions: the HD model bursts into its own beams, stones and boards
struct Piece{Sub s;V3 c,p,v,ax;float ang=0,spin=0,r=.3f;bool rest=false;};
struct Burst{int id;Mat m0;float age=0;std::vector<Piece> pc;u32 col;};static std::vector<std::unique_ptr<Burst>> bursts;
static float Rnd(){return rand()/(float)RAND_MAX*2-1;}
typedef void(__cdecl*FnX)(void*,Mat*,V3*,float,float,int);static FnX oX;
static bool Explode(u8*o,const Mat&W,V3 at,float force){if(!eng::hd||!eng::ok||!gpu::dev||!RealObject(o))return false;LK;if(!loaded)LoadAll();int id=MeshId(*(void**)(o+0x7c));auto it=models.find(id);if(it==models.end()||!it->second->inv.empty()||bursts.size()>=24)return false;Model&M=*it->second;Cpu*C=GetCpu(id,M,o);if(!C)return false;
  int l=std::min<int>(1,M.lod.size()-1);const Parts&P=C->lod[l];float sc=sqrtf(W.m[3]*W.m[3]+W.m[4]*W.m[4]+W.m[5]*W.m[5]),z=std::max(M.rad*.34f,.25f/std::max(sc,.01f));std::map<std::array<int,3>,std::vector<u32>> g;for(size_t i=0;i<P.cen.size();i++){V3 c=P.cen[i];g[{(int)floorf(c.x/z+.5f),(int)floorf(c.y/z),(int)floorf(c.z/z+.5f)}].push_back(i);}
  auto B=std::make_unique<Burst>();B->id=id;B->m0=W;B->col=~0u;for(auto&q:g){std::vector<u8> keep(P.cen.size());V3 c{};for(u32 i:q.second){keep[i]=1;c=c+P.cen[i];}c=c*(1.f/q.second.size());B->pc.emplace_back();Piece&p=B->pc.back();MakeSub(p.s,*C,M,l,keep,.3f/(sc*sc));p.c=c;p.p=Pt(W,c);p.r=z*sc*.3f;V3 d=p.p-at;float n=sqrtf(dot(d,d));d=n>.01f?d*(1/n):V3{0,1,0};float f=force*(.6f+.4f*fabsf(Rnd()));p.v=d*f+V3{Rnd()*f*.3f,fabsf(Rnd())*f*.45f+2,Rnd()*f*.3f};V3 a{Rnd(),Rnd(),Rnd()};float k=sqrtf(dot(a,a))+.01f;p.ax=a*(1/k);p.spin=Rnd()*7;}
  Log("burst %d: %u pieces, force %.1f",id,(u32)B->pc.size(),force);bursts.push_back(std::move(B));return true;}
static void __cdecl hX(void*o,Mat*m,V3*at,float force,float u,int b){if(!Explode((u8*)o,*m,*at,force))oX(o,m,at,force,u,b);}
static Mat Spin(V3 a,float t){float c=cosf(t),s=sinf(t),k=1-c;return Mat{{c+a.x*a.x*k,a.y*a.x*k+a.z*s,a.z*a.x*k-a.y*s,a.x*a.y*k-a.z*s,c+a.y*a.y*k,a.z*a.y*k+a.x*s,a.x*a.z*k+a.y*s,a.y*a.z*k-a.x*s,c+a.z*a.z*k,0,0,0}};}
void Debris(){if(bursts.empty()||!eng::hd||!gpu::dev)return;LK;static DWORD last;DWORD now=GetTickCount();float dt=std::min((now-last)*.001f,.05f);last=now;if(!G<u32>(0xEA9EC0))dt=0; // paused
  for(size_t b=0;b<bursts.size();){Burst&B=*bursts[b];B.age+=dt;if(B.age>9){bursts.erase(bursts.begin()+b);continue;}b++;Model&M=*models[B.id];float shrink=std::clamp((9-B.age)/1.5f,.02f,1.f);
    for(auto&p:B.pc){if(!p.rest&&dt>0){p.v.y-=9.8f*dt;p.p=p.p+p.v*dt;p.ang+=p.spin*dt;float g=ter::On()?ter::Height(p.p.x,p.p.z):-1e9f;if(g<-1e8f){int c[3]={(int)(p.p.x*6553.6f),(int)(p.p.z*6553.6f),0};g=((float(__fastcall*)(const void*))0x803090)(c);}g+=p.r*.5f;if(p.p.y<g){p.p.y=g;p.v.y=p.v.y<-1.5f?-p.v.y*.32f:0;p.v.x*=.6f;p.v.z*=.6f;p.spin*=.45f;if(p.v.y==0&&p.v.x*p.v.x+p.v.z*p.v.z<.05f)p.rest=true;}}
      if(!p.s.ib)continue;Mat T={{shrink,0,0,0,shrink,0,0,0,shrink,0,0,0}},W=B.m0;V3 c=Pt(B.m0,p.c);W.m[9]-=c.x;W.m[10]-=c.y;W.m[11]-=c.z;W=Mul(Mul(W,T),Spin(p.ax,p.ang));W.m[9]+=p.p.x;W.m[10]+=p.p.y;W.m[11]+=p.p.z;
      const Mat&C=E_W2CLIP;if(C.m[2]*p.p.x+C.m[5]*p.p.y+C.m[8]*p.p.z+C.m[11]<-2)continue;u8 fo[0x80]={};*(int*)(fo+0xc)=-1;*(Mat*)(fo+0x14)=W;*(u32*)(fo+0x4c)=Lit(p.p,B.col);Fx x;x.ib=p.s.ib;fx=&x;Emit(M,fo,&p.s.L,nullptr);fx=nullptr;}}}

// ---- test commands (only in the test copy): one line in cmd.txt, aimed at the nearest object to x z
static std::map<u8*,int> known;
#define SEE(N,A,K,S,L) static void(__fastcall*o##N)(u8*);static void __fastcall h##N(u8*t){known[t]=K;o##N(t);}
SEE(Ab,0,1,0,0) SEE(Fi,0,3,0,0)
static void(__fastcall*oTr)(u8*);static void __fastcall hTr(u8*t){if(testing)known[t]=2;if(*(void**)(t+0x44)){float l=std::clamp(*(float*)(t+0x48),0.f,1.f);treeBurn=std::clamp((1-l)*1.15f,.03f,1.f);treeDim=l>.9f?std::max(50.f,255-(1-l)*2550)/255:50/255.f;}oTr(t);treeBurn=0;}
static u8*Pick(int kind,float x,float z){u8*b=nullptr;float bd=1e9f;for(auto&k:known)if(k.second==kind&&!IsBadReadPtr(k.first,0x100)){u8*o=*(u8**)(k.first+0x40);if(!RealObject(o))continue;float*p=(float*)(o+0x38),d=hypotf(p[0]-x,p[2]-z);if(d<bd)bd=d,b=k.first;}if(b)Log("test: object %p mesh %d, %.1f m away",b,MeshId(*(void**)(*(u8**)(b+0x40)+0x7c)),bd);return b;}
static std::map<u8*,float> hold;
static void Commands(){for(auto i=hold.begin();i!=hold.end();)if(IsBadReadPtr(i->first,0x40))i=hold.erase(i);else{*(float*)(i->first+0x34)=i->second;++i;}static DWORD t;if(!testing||GetTickCount()-t<200)return;t=GetTickCount();FILE*f=DEVFILE("cmd.txt");if(!f){known.clear();return;}char c[32]="";float a[8]={};int n=fscanf(f,"%31s %f %f %f %f %f %f %f %f",c,a,a+1,a+2,a+3,a+4,a+5,a+6,a+7);fclose(f);remove("cmd.txt");if(n<1)return;Log("test command %s %g %g",c,a[0],a[1]);
  if(!strcmp(c,"list")){for(auto&k:known)if(!IsBadReadPtr(k.first,0x100)){u8*o=*(u8**)(k.first+0x40);if(RealObject(o)){float*p=(float*)(o+0x38);Log("known %d mesh %d at %.1f %.1f %.1f",k.second,MeshId(*(void**)(o+0x7c)),p[0],p[1],p[2]);}}return;}
  if(!strcmp(c,"time")){((void(__stdcall*)(float))0x5E22A0)(a[0]);Log("time %.1f",a[0]);return;}if(!strcmp(c,"light")){ter::CB T;ter::Fill(T,false);Log("hour %.1f land light %.3f %.3f %.3f",*(float*)0xBF3380,T.light[0],T.light[1],T.light[2]);return;}if(!strcmp(c,"lamp")){lamp=a[0]>0?0xffffffff:0;return;}
  int kind=(int)a[2];u8*b=Pick(kind,a[0],a[1]);if(!b)return;if(!strcmp(c,"site")){FragM*&F=*(FragM**)(b+0x90);if(!F){F=(FragM*)((void*(__cdecl*)(u32))0x7C64EE)(0x28);((void(__thiscall*)(void*,void*))0x7F6F00)(F,*(u8**)(b+0x40));F->np=0;}*(float*)(b+0x48)=a[3];return;}if(!strcmp(c,"mesh")){u32*q=G<u32*>(0xE9FE34);u32 i=(u32)a[3];if(q&&i<q[0]&&q[1+i]){u8*o=*(u8**)(b+0x40);*(u32*)(o+0x7c)=q[1+i];FragM*&F=*(FragM**)(b+0x90);F=nullptr;*(float*)(b+0x48)=1;}return;}if(!strcmp(c,"whole")){*(FragM**)(b+0x90)=nullptr;*(float*)(b+0x48)=1;return;}if(!strcmp(c,"status")){u32&w=*(u32*)(*(u8**)(b+0x40)+4);w=(w&~(7u<<21))|((u32)a[3]&7)<<21;return;}if(!strcmp(c,"snow")){*(int*)(*(u8**)(b+0x40)+0x58)=(int)a[3];return;}u8*o=*(u8**)(b+0x40);V3 p=*(V3*)(o+0x38);
  if(!strcmp(c,"fire"))((void(__cdecl*)(void*,float))0x72EF60)(b,a[3]);
  else if(!strcmp(c,"hit")&&kind==1){FragM*&F=*(FragM**)(b+0x90);if(!F){F=(FragM*)((void*(__cdecl*)(u32))0x7C64EE)(0x28);((void(__thiscall*)(void*,void*))0x7F6F00)(F,o);}V3 at=p+V3{a[4],a[5],a[6]},v={-a[4]*a[7]*.3f,0,-a[6]*a[7]*.3f};((void(__thiscall*)(void*,V3*,V3*,float,void*))0x7F7D40)(F,&at,&v,a[3],b);float left=((float(__thiscall*)(void*))0x7F7230)(F);Log("hit: %d pieces, %.2f left, life %.2f",F->np,left,*(float*)(b+0x48));float d=*(float*)(b+0x48)-left;if(d>0)((float(__thiscall*)(void*,float,void*))0x405D90)(b,d,nullptr);}
  else if(!strcmp(c,"char")){if(a[3]<0){hold.clear();return;}u8*f=*(u8**)(b+0x44);if(!f)((void(__cdecl*)(void*,float))0x72EF60)(b,1000);f=*(u8**)(b+0x44);if(f&&a[3]<0){hold.clear();}else if(f){hold[f]=a[3];Log("held at %.2f",a[3]);}else Log("no fire");}
  else if(!strcmp(c,"grow")){for(auto&k:known)if(k.second==3&&!IsBadReadPtr(k.first,0x130)){u8*f=k.first,*q=*(u8**)(f+0x40);if(!RealObject(q)||hypotf(*(float*)(q+0x38)-a[0],*(float*)(q+0x40)-a[1])>30)continue;u8*ti=*(u8**)(f+0x120);*(float*)(f+0xd0)=a[3]*(*(float*)(ti+0x124)+1);*(float*)(f+0xdc)=a[4]*(*(float*)(ti+0x130));}}
  else if(!strcmp(c,"dump")){for(int i=0x44;i<0x140;i+=4)Log("  +%x %08x %g",i,*(u32*)(b+i),*(float*)(b+i));}
  else if(!strcmp(c,"life"))*(float*)(b+0x48)=a[3];
  else if(!strcmp(c,"burst")){Mat W=*(Mat*)(o+0x14);V3 at=p+V3{0,-1,0};hX(o,&W,&at,a[3],0,0);}}
void DamageTick(){Commands();DWORD now=GetTickCount();static DWORD t;if(now-t<5000)return;t=now;LK;for(auto i=burning.begin();i!=burning.end();)i=now-i->second.t>5000?burning.erase(i):std::next(i);for(auto i=broken.begin();i!=broken.end();)i=i->second.main&&now-i->second.used>60000?broken.erase(i):std::next(i);}
static bool InstallDamage(){testing=DEVBUILD;bool k=eng::Hook(0x7F7960,(void*)hF,(void**)&oF,"\x83\xec\x1c\x53\x8b\xd9\x8b\x43\x10",9)&&eng::Hook(0x7F70E0,(void*)hFD,(void**)&oFD,"\x53\x8b\xd9\x8b\x43\x04",6)&&eng::Hook(0x76EB20,(void*)hFC,(void**)&oFC,"\x83\xec\x0c\x56\x57",5)
  &&eng::Hook(0x730570,(void*)hBurn,&oBurn,"\xd9\x41\x34\xd8\x0d\x70\xb2\x8a\x00",9)&&eng::Hook(0x816AD0,(void*)hB,(void**)&oB,"\x55\x8b\xec\x83\xec\x7c",6)&&eng::Hook(0x6812B0,(void*)hX,(void**)&oX,"\x8b\x4c\x24\x04\x8b\x01",6);
  if(k)k=eng::Hook(0x74AB00,(void*)hTr,(void**)&oTr,"\x81\xec\xac\x00\x00\x00",6);
  if(k&&testing)k=eng::Hook(0x515F70,(void*)hAb,(void**)&oAb,"\x83\xec\x30\x53\x55",5)&&eng::Hook(0x528570,(void*)hFi,(void**)&oFi,"\x83\xec\x1c\x55\x56",5);Log("damage hooks %s",k?"installed":"FAILED");return k;}
