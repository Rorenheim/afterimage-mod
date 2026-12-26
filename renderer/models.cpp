// HD models: replaces the engine's drawing of an object when Data/HD/models/<mesh id>.hdm exists
#include "engine.h"
#include "light.h"
#include <array>
#include <set>
#include <unordered_map>
typedef uint64_t u64; typedef int64_t i64;
namespace cit{bool Draw(u8*o,float built=1);void Install();}
namespace ctr{bool Draw(u8*o,const Mat*l);bool Eye(u8*o);void Install();void Enter(void*o);}
namespace mdl{
struct Range{int tex;u32 start,count,flags;};struct Lod{float px;std::vector<Range> r;};
struct Model{Com<ID3D11Buffer> v,i;std::vector<Lod> lod;float rad=1,cy=0;std::vector<Mat> inv;std::vector<float> win;};
struct Head{char m[4];u32 nv,ni,nl;float rad,cy;};
static std::map<int,std::unique_ptr<Model>> models;static std::map<int,Com<ID3D11ShaderResourceView>> texs;static bool loaded=false;static Com<ID3D11Buffer> cbT,cbO,cbB;
static u32 hits,falls;static std::map<u32,u32> seen;
static ID3D11ShaderResourceView* Tex(int id){if(id<0)return nullptr;auto it=texs.find(id);if(it!=texs.end())return it->second;auto&s=texs[id];char n[64];sprintf(n,"Data\\HD\\models\\t%d.bin",id);FILE*f=fopen(n,"rb");u32 h[2];if(!f||fread(h,4,2,f)!=2){Log("%s missing",n);if(f)fclose(f);return nullptr;}
  std::vector<u8> b(h[0]*h[1]*4);if(fread(b.data(),1,b.size(),f)!=b.size())Log("%s is short",n);fclose(f);D3D11_TEXTURE2D_DESC d={};d.Width=h[0];d.Height=h[1];d.ArraySize=1;d.SampleDesc.Count=1;d.Format=DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;d.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;d.MiscFlags=D3D11_RESOURCE_MISC_GENERATE_MIPS;Com<ID3D11Texture2D>t;gpu::dev->CreateTexture2D(&d,nullptr,t.put());gpu::ctx->UpdateSubresource(t,0,nullptr,b.data(),h[0]*4,0);gpu::dev->CreateShaderResourceView(t,nullptr,s.put());gpu::ctx->GenerateMips(s);return s;}
// characters (texture numbers from 1000): t<id>.bin colour + gloss, n<id>.bin relief
static ID3D11ShaderResourceView* Relief(int id){static std::map<int,Com<ID3D11ShaderResourceView>> ns;if(id<1000)return nullptr;auto it=ns.find(id);if(it!=ns.end())return it->second;auto&s=ns[id];char n[64];sprintf(n,"Data\\HD\\models\\n%d.bin",id);FILE*f=fopen(n,"rb");u32 h[2];if(!f||fread(h,4,2,f)!=2){Log("%s missing",n);if(f)fclose(f);return nullptr;}
  std::vector<u8> b(h[0]*h[1]*4);if(fread(b.data(),1,b.size(),f)!=b.size())Log("%s is short",n);fclose(f);D3D11_TEXTURE2D_DESC d={};d.Width=h[0];d.Height=h[1];d.ArraySize=1;d.SampleDesc.Count=1;d.Format=DXGI_FORMAT_R8G8B8A8_UNORM;d.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;d.MiscFlags=D3D11_RESOURCE_MISC_GENERATE_MIPS;Com<ID3D11Texture2D>t;gpu::dev->CreateTexture2D(&d,nullptr,t.put());gpu::ctx->UpdateSubresource(t,0,nullptr,b.data(),h[0]*4,0);gpu::dev->CreateShaderResourceView(t,nullptr,s.put());gpu::ctx->GenerateMips(s);return s;}
static Com<ID3D11ShaderResourceView> mat[2];
static void LoadMats(){FILE*f=fopen("Data\\HD\\models\\mats.bin","rb");u32 h[3];if(!f||fread(h,4,3,f)!=3||memcmp(h,"BWMT",4)){Log("mats.bin missing");if(f)fclose(f);return;}fseek(f,h[1]*4,SEEK_CUR);u32 z=h[2];std::vector<u8> b(z*z*4);
  for(int k=0;k<2;k++){D3D11_TEXTURE2D_DESC d={};d.Width=d.Height=z;d.ArraySize=h[1];d.SampleDesc.Count=1;d.Format=DXGI_FORMAT_R8G8B8A8_UNORM;d.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;d.MiscFlags=D3D11_RESOURCE_MISC_GENERATE_MIPS;Com<ID3D11Texture2D>t;if(FAILED(gpu::dev->CreateTexture2D(&d,nullptr,t.put()))){Log("material array failed");break;}u32 mips=0;for(u32 q=z;q;q>>=1)mips++;
   for(u32 i=0;i<h[1];i++){if(fread(b.data(),1,b.size(),f)!=b.size()){Log("mats.bin is short");break;}gpu::ctx->UpdateSubresource(t,i*mips,nullptr,b.data(),z*4,0);}gpu::dev->CreateShaderResourceView(t,nullptr,mat[k].put());gpu::ctx->GenerateMips(mat[k]);}fclose(f);Log("model materials: %u",h[1]);}
static std::set<int> stages; // <id>s<status>.hdm: scaffold, graves; read when first needed
static int Key(const char*n){const char*z=strchr(n,'s');return atoi(n)+(z?1000*atoi(z+1):0);}
static u32 LoadOne(const char*name){u32 bytes=0;std::string p=std::string("Data\\HD\\models\\")+name;FILE*f=fopen(p.c_str(),"rb");Head k;if(!f)return 0;if(fread(&k,sizeof k,1,f)!=1||(memcmp(k.m,"BWM1",4)&&memcmp(k.m,"BWM2",4))){Log("%s: bad file",p.c_str());fclose(f);return 0;}
    auto m=std::make_unique<Model>();m->rad=k.rad;m->cy=k.cy;for(u32 l=0;l<k.nl;l++){Lod L;u32 nr;fread(&L.px,4,1,f);fread(&nr,4,1,f);L.r.resize(nr);fread(L.r.data(),sizeof(Range),nr,f);m->lod.push_back(L);}
    u32 vs=24;if(k.m[3]=='2'){vs=32;u32 nb=0;fread(&nb,4,1,f);if(nb>96){Log("%s: too many bones",p.c_str());fclose(f);return 0;}m->inv.resize(nb);fread(m->inv.data(),48,nb,f);}
    std::vector<u8> v(k.nv*vs);std::vector<u32> ix(k.ni);bool ok=fread(v.data(),vs,k.nv,f)==k.nv&&fread(ix.data(),4,k.ni,f)==k.ni;fclose(f);if(!ok||!k.ni){Log("%s is short",p.c_str());return 0;}
    D3D11_BUFFER_DESC d={(u32)v.size(),D3D11_USAGE_IMMUTABLE,D3D11_BIND_VERTEX_BUFFER,0,0,0};D3D11_SUBRESOURCE_DATA s={v.data(),0,0};HRESULT a=gpu::dev->CreateBuffer(&d,&s,m->v.put());d.ByteWidth=k.ni*4;d.BindFlags=D3D11_BIND_INDEX_BUFFER;s.pSysMem=ix.data();HRESULT b=gpu::dev->CreateBuffer(&d,&s,m->i.put());if(FAILED(a)||FAILED(b)){Log("%s: buffer failed",p.c_str());return 0;}bytes+=(u32)v.size()+k.ni*4;int key=Key(name);models[key]=std::move(m);return bytes;}
static Model*Stage(int id,int st){int k=id+1000*st;if(!stages.count(k))return nullptr;auto i=models.find(k);if(i==models.end()){char n[32];sprintf(n,"%ds%d.hdm",id,st);if(!LoadOne(n)){stages.erase(k);return nullptr;}i=models.find(k);}return i->second.get();}
static void LoadAll(){loaded=true;LoadMats();WIN32_FIND_DATAA fd;HANDLE h=FindFirstFileA("Data\\HD\\models\\*.hdm",&fd);u32 n=0,bytes=0;if(h!=INVALID_HANDLE_VALUE){do{int key=Key(fd.cFileName);if(key>=1000){stages.insert(key);continue;}u32 z=LoadOne(fd.cFileName);bytes+=z;n+=z>0;}while(FindNextFileA(h,&fd));FindClose(h);}
  if(FILE*f=fopen("Data\\HD\\models\\windows.bin","rb")){u32 c=0,k[2];fread(&c,4,1,f);while(c--&&fread(k,4,2,f)==2&&k[1]<=16){std::vector<float> w(k[1]*12);if(fread(w.data(),48,k[1],f)!=k[1])break;auto i=models.find(k[0]);if(i!=models.end())i->second->win=w;}fclose(f);}
  auto mk=[&](u32 z,Com<ID3D11Buffer>&o){D3D11_BUFFER_DESC b={z,D3D11_USAGE_DYNAMIC,D3D11_BIND_CONSTANT_BUFFER,D3D11_CPU_ACCESS_WRITE,0,0};gpu::dev->CreateBuffer(&b,nullptr,o.put());};mk(sizeof(ter::CB),cbT);mk(128+16*48,cbO);mk(96*48,cbB);Log("HD models: %u, %u KB",n,bytes/1024);}
void MatViews(ID3D11ShaderResourceView**o){if(!loaded)LoadAll();o[0]=mat[0];o[1]=mat[1];}
static int MeshId(void*mesh){static std::map<void*,int> ids;static u32 cnt=0;u32*p=G<u32*>(0xE9FE34);if(!p)return -1;if(cnt!=p[0]){ids.clear();cnt=p[0];for(u32 i=0;i<cnt&&i<4096;i++)ids.emplace((void*)p[1+i],i);}auto it=ids.find(mesh);return it==ids.end()?-1:it->second;}
static Mat Mul(const Mat&a,const Mat&b){Mat r;for(int i=0;i<4;i++)for(int j=0;j<3;j++)r.m[i*3+j]=a.m[i*3]*b.m[j]+a.m[i*3+1]*b.m[3+j]+a.m[i*3+2]*b.m[6+j]+(i==3?b.m[9+j]:0);return r;}
static Mat Inv(const Mat&a){const float*m=a.m;Mat r;double d=m[0]*(double)(m[4]*m[8]-m[5]*m[7])-m[1]*(double)(m[3]*m[8]-m[5]*m[6])+m[2]*(double)(m[3]*m[7]-m[4]*m[6]);double k=d?1/d:0;
  r.m[0]=(m[4]*m[8]-m[5]*m[7])*k;r.m[1]=(m[2]*m[7]-m[1]*m[8])*k;r.m[2]=(m[1]*m[5]-m[2]*m[4])*k;r.m[3]=(m[5]*m[6]-m[3]*m[8])*k;r.m[4]=(m[0]*m[8]-m[2]*m[6])*k;r.m[5]=(m[2]*m[3]-m[0]*m[5])*k;r.m[6]=(m[3]*m[7]-m[4]*m[6])*k;r.m[7]=(m[1]*m[6]-m[0]*m[7])*k;r.m[8]=(m[0]*m[4]-m[1]*m[3])*k;for(int j=0;j<3;j++)r.m[9+j]=-(m[9]*r.m[j]+m[10]*r.m[3+j]+m[11]*r.m[6+j]);return r;}
// what a special state adds to a normal draw: a reduced index buffer, the object it belongs to, a height to cut at
struct Fx{ID3D11Buffer*ib=nullptr;void*who=nullptr;float clipY=-1e9f,ch=0;};static Fx*fx=nullptr;static float Charred(void*o);static float treeBurn=0,treeDim=1;
static u32 lamp; // test: light every window
static void CastModel(Model&M,const Lod&S,const void*O,ID3D11Buffer*ib,const Mat*bones,const float*w,float r){lit::Cast(w,r,[&](ID3D11DeviceContext*c){D3D11_MAPPED_SUBRESOURCE q;c->Map(cbO,0,D3D11_MAP_WRITE_DISCARD,0,&q);memcpy(q.pData,O,128);c->Unmap(cbO,0);ID3D11Buffer*b=cbO;c->VSSetConstantBuffers(3,1,&b);c->PSSetConstantBuffers(3,1,&b);
   if(bones){c->Map(cbB,0,D3D11_MAP_WRITE_DISCARD,0,&q);float*d=(float*)q.pData;for(size_t b=0;b<M.inv.size();b++)for(int r=0;r<3;r++)for(int k=0;k<4;k++)*d++=bones[b].m[k*3+r];c->Unmap(cbB,0);b=cbB;c->VSSetConstantBuffers(4,1,&b);}
   u32 st=bones?32:24,of=0;b=M.v;c->IASetVertexBuffers(0,1,&b,&st,&of);c->IASetIndexBuffer(ib,DXGI_FORMAT_R32_UINT,0);c->IASetInputLayout(bones?gpu::ils:gpu::ilm);c->VSSetShader(bones?gpu::vskn:gpu::vmod,nullptr,0);bool cut=((const float*)O)[19]>-1e8f;
   for(auto&g:S.r){bool leaf=g.tex>=0&&g.tex<1000;c->PSSetShader(leaf||cut?lit::PsLeaf():nullptr,nullptr,0);if(leaf){ID3D11ShaderResourceView*t=Tex(g.tex);c->PSSetShaderResources(11,1,&t);}c->DrawIndexed(g.count,g.start,0);}});}
// what is drawn after the shadow step (things carried in the hand) casts its shadow at the start of the next frame
struct Late{Model*M;const Lod*L;float O[32],w[3],r;std::vector<Mat> B;};static std::vector<Late> late;
void CastLate(){std::vector<Late> q;q.swap(late);for(auto&l:q)CastModel(*l.M,*l.L,l.O,l.M->i,l.B.empty()?nullptr:l.B.data(),l.w,l.r);}
static bool Emit(Model&M,u8*o,const Lod*L,const Mat*bones){
  u32 fl=*(u32*)(o+4);const float*m=(float*)(o+0x14);float sc=sqrtf(m[3]*m[3]+m[4]*m[4]+m[5]*m[5]);ter::CB T;ter::Fill(T,false);u32 col=*(u32*)(o+0x4c);
  float ch=Charred(fx&&fx->who?fx->who:o);if(fx)ch=std::max(ch,fx->ch);float dim=treeBurn>0?treeDim:1-.684f*ch; // the engine has darkened burning things already
  for(int k=0;k<3;k++)T.light[k]=1; // the shared light does the rest
  bool al=fl&0x80;T.light[3]=al?(col>>24)/255.f:1.f;
  struct{float m[4][4];float a[4],b[4],c[4],wn[4],wq[16*12];}O;memset(&O,0,128);u32 wc=lamp?lamp:*(u32*)(o+0x54);if(wc&&!M.win.empty()){O.wn[0]=M.win.size()/12;for(int k=0;k<3;k++)O.wn[1+k]=((wc>>(16-8*k))&255)/255.f;memcpy(O.wq,M.win.data(),M.win.size()*4);lit::Windows(m,M.win.data(),M.win.size()/12,O.wn+1);}for(int y=0;y<3;y++){for(int x=0;x<4;x++)O.m[y][x]=m[x*3+y];}O.m[3][3]=1;int sn=*(int*)(o+0x58);O.a[0]=sn>=5?std::min(sn,255)/255.f:0;O.a[1]=(GetTickCount()%3600000)*.001f;O.a[2]=sc;O.a[3]=fx?fx->clipY:-1e9f;
  u32 sp=*(u32*)(o+0x50);for(int k=0;k<3;k++)O.b[k]=((sp>>(16-8*k))&255)/255.f;O.b[3]=ch;if(treeBurn>0){O.c[0]=treeBurn;O.b[3]=treeBurn;O.b[0]=std::max(O.b[0],.34f);O.b[1]=std::max(O.b[1],.16f);O.b[2]=std::max(O.b[2],.04f);}
  D3D11_MAPPED_SUBRESOURCE q;gpu::ctx->Map(cbT,0,D3D11_MAP_WRITE_DISCARD,0,&q);memcpy(q.pData,&T,sizeof T);gpu::ctx->Unmap(cbT,0);gpu::ctx->Map(cbO,0,D3D11_MAP_WRITE_DISCARD,0,&q);memcpy(q.pData,&O,128+(size_t)O.wn[0]*48);gpu::ctx->Unmap(cbO,0);
  if(bones){gpu::ctx->Map(cbB,0,D3D11_MAP_WRITE_DISCARD,0,&q);float*d=(float*)q.pData;for(size_t b=0;b<M.inv.size();b++)for(int r=0;r<3;r++)for(int c=0;c<4;c++)*d++=bones[b].m[c*3+r];gpu::ctx->Unmap(cbB,0);ID3D11Buffer*z=cbB;gpu::ctx->VSSetConstantBuffers(4,1,&z);}
  eng::BindFrame();ID3D11Buffer*B[2]={cbT,cbO};gpu::ctx->VSSetConstantBuffers(2,2,B);gpu::ctx->PSSetConstantBuffers(2,2,B);
  if(!gpu::ModelBegin(M.v,fx&&fx->ib?fx->ib:M.i.p,al,bones!=nullptr))return false;ID3D11ShaderResourceView*mt[2]={mat[0],mat[1]};gpu::ctx->PSSetShaderResources(12,2,mt);for(auto&g:L->r){if(g.tex>=1000){ID3D11ShaderResourceView*r=Relief(g.tex);gpu::ctx->PSSetShaderResources(14,1,&r);}gpu::ModelRange(Tex(g.tex),g.start,g.count);}hits++;{float w[3]={m[9]+m[3]*M.cy,m[10]+m[4]*M.cy,m[11]+m[5]*M.cy};if(!al&&lit::phase==lit::WORLD)CastModel(M,*L,&O,fx&&fx->ib?fx->ib:M.i.p,bones,w,M.rad*sc);
   else if(lit::phase==lit::AFTER&&T.light[3]>.5f&&!(fx&&fx->ib)&&late.size()<64){Late l;l.M=&M;l.L=L;memcpy(l.O,&O,128);memcpy(l.w,w,12);l.r=M.rad*sc;if(bones)l.B.assign(bones,bones+M.inv.size());late.push_back(std::move(l));}}return true;}
// people, animals and gates: the engine poses the bones (bone space -> clip space), then draws each part of the mesh; we take over at the first part
static u8*cur;static int part;static bool took;
static bool Skinned(u8*o){int id=MeshId(*(void**)(o+0x7c));if(!eng::hd||!eng::ok||!gpu::dev||eng::scene!=SC_NONE)return false;LK;if(!loaded)LoadAll();auto it=models.find(id);if(it==models.end()||it->second->inv.empty())return false;Model&M=*it->second;u32 fl=*(u32*)(o+4);
  if((fl>>21&7)||(fl>>27&1)||*(int*)(o+0xc)>=0){falls++;return false;}const Mat*l=G<Mat*>(0xC37D9C);if(!l)return false;Mat ic=Inv(E_W2CLIP),B[96];for(size_t b=0;b<M.inv.size();b++)B[b]=Mul(M.inv[b],Mul(l[b],ic));
  const Mat&C=E_W2CLIP;const float*m=(float*)(o+0x14);float sc=sqrtf(m[3]*m[3]+m[4]*m[4]+m[5]*m[5]),lx=sqrtf(C.m[0]*C.m[0]+C.m[3]*C.m[3]+C.m[6]*C.m[6]),z=C.m[2]*m[9]+C.m[5]*m[10]+C.m[8]*m[11]+C.m[11];float px=M.rad*sc*lx/std::max(z,.1f)*std::min<float>(gpu::W,1920+(gpu::W-1920)*.2f)*lit::detail*.5f;const Lod*L=&M.lod.back();for(auto&q:M.lod)if(px>=q.px){L=&q;break;}
  return Emit(M,o,L,B);}
// hill forests (meshes 270-273): the patches are built on a flat base; every tree is set on the HD ground, those in water or on cliffs are left out
static Model*Grounded(int id,const float*m){
  struct Patch{float m[12];int id;std::unique_ptr<Model> d;};static std::vector<Patch> made;for(auto&q:made)if(q.id==id&&!memcmp(q.m,m,48))return q.d.get();if(made.size()>=48)made.erase(made.begin());
  Model&S=*models[id];char n[48];sprintf(n,"Data\\HD\\models\\%d.hdm",id);FILE*f=fopen(n,"rb");if(!f)return nullptr;Head k;if(fread(&k,sizeof k,1,f)!=1){fclose(f);return nullptr;}for(u32 l=0;l<k.nl;l++){u32 h[2];fread(h,4,2,f);fseek(f,h[1]*sizeof(Range),SEEK_CUR);}
  struct V{float p[3];u32 r[3];};std::vector<V> v(k.nv);std::vector<u32> ix(k.ni);bool ok=fread(v.data(),24,k.nv,f)==k.nv&&fread(ix.data(),4,k.ni,f)==k.ni;fclose(f);if(!ok)return nullptr;
  std::vector<u32> up(k.nv);for(u32 i=0;i<k.nv;i++)up[i]=i;auto root=[&](u32 a){while(up[a]!=a)a=up[a]=up[up[a]];return a;};
  std::unordered_map<u64,u32> at;at.reserve(k.nv);for(u32 i=0;i<k.nv;i++){u64 h=1469598103934665603ull;for(int j=0;j<3;j++){h^=(u32)(int)lroundf(v[i].p[j]*200);h*=1099511628211ull;}auto e=at.emplace(h,i);if(!e.second)up[root(i)]=root(e.first->second);}at.clear();
  for(u32 i=0;i+2<k.ni;i+=3){u32 a=root(ix[i]);up[root(ix[i+1])]=a;up[root(ix[i+2])]=a;}
  struct T{float x,z,dy;bool keep;};std::vector<T> t;for(auto&q:v)if(q.p[1]<-.35f&&(q.r[1]>>24)!=255){bool w=false;for(auto&e:t)if(fabsf(e.x-q.p[0])<.7f&&fabsf(e.z-q.p[2])<.7f){w=true;break;}if(!w)t.push_back({q.p[0],q.p[2],0,false});}if(t.empty())return nullptr;
  float sy=m[4]?m[4]:1,lo=1e9f,hi=-1e9f;u32 kept=0;for(auto&e:t){float x=m[9]+m[0]*e.x+m[6]*e.z,z=m[11]+m[2]*e.x+m[8]*e.z,h=ter::Height(x,z),a=(ter::Height(x+2,z)-ter::Height(x-2,z))/4,b=(ter::Height(x,z+2)-ter::Height(x,z-2))/4,g=sqrtf(a*a+b*b);float tip=h-(ter::Height(x+9,z)+ter::Height(x-9,z)+ter::Height(x,z+9)+ter::Height(x,z-9))/4;e.keep=h>1.2f&&g<1.1f&&tip<2.6f;e.dy=(h-.25f*g-m[10])/sy;if(e.keep){kept++;lo=std::min(lo,e.dy);hi=std::max(hi,e.dy+14);}}
  struct C{float x=0,z=0;u32 n=0;int t=-1;};std::vector<C> c(k.nv);for(u32 i=0;i<k.nv;i++){C&q=c[root(i)];q.x+=v[i].p[0];q.z+=v[i].p[2];q.n++;}
  float rad=1,cy=kept?(lo+hi)/2:0;for(u32 i=0;i<k.nv;i++){C&q=c[root(i)];if(q.t<0){float x=q.x/q.n,z=q.z/q.n,best=1e9f;for(size_t j=0;j<t.size();j++){float d=(t[j].x-x)*(t[j].x-x)+(t[j].z-z)*(t[j].z-z);if(d<best){best=d;q.t=j;}}}const T&e=t[q.t];
    if(!e.keep){v[i].p[0]=v[i].p[2]=0;v[i].p[1]=cy;continue;}v[i].p[1]+=e.dy;float d=v[i].p[0]*v[i].p[0]+v[i].p[2]*v[i].p[2]+(v[i].p[1]-cy)*(v[i].p[1]-cy);rad=std::max(rad,sqrtf(d));}
  auto M=std::make_unique<Model>();M->i=S.i;M->lod=S.lod;M->rad=rad;M->cy=cy;D3D11_BUFFER_DESC d={k.nv*24,D3D11_USAGE_IMMUTABLE,D3D11_BIND_VERTEX_BUFFER,0,0,0};D3D11_SUBRESOURCE_DATA sd={v.data(),0,0};if(FAILED(gpu::dev->CreateBuffer(&d,&sd,M->v.put())))return nullptr;
  Log("forest %d at %.0f %.0f: %u of %u trees on the ground",id,m[9],m[11],kept,(u32)t.size());Patch q;memcpy(q.m,m,48);q.id=id;q.d=std::move(M);made.push_back(std::move(q));return made.back().d.get();}
typedef void(__fastcall*FnS)(void*,int);static FnS oP,oU;
static bool Part(){if(!cur)return false;if(!part++)took=Skinned(cur);return took;}
static void __fastcall hP(void*s,int e){if(!Part())oP(s,e);} static void __fastcall hU(void*s,int e){if(!Part())oU(s,e);}
// at night parts with windows skip the submesh call and draw their primitives directly
typedef void(__fastcall*FnR)(void*);static FnR oR,oL;static void __fastcall hR(void*s){if(!Part())oR(s);} static void __fastcall hL(void*s){if(!Part())oL(s);}
static bool Draw(u8*o,int kind){if(!kind&&ctr::Eye(o))return true;void*mesh=*(void**)(o+0x7c);int id=MeshId(mesh);
  if(id>=0&&!(seen[kind<<16|id]++))Log("object draw kind %d mesh %d",kind,id);
  if(id<0&&mesh){static std::set<void*> un;static bool t=DEVBUILD;if(t&&un.size()<300&&un.insert(mesh).second){u32 n=*(u32*)((u8*)mesh+0xC);u32**s=*(u32***)((u8*)mesh+0x10);Log("unnamed mesh %p kind %d parts %u prims %u at %.0f %.0f %.0f",mesh,kind,n,s&&n&&n<999&&s[0]?s[0][1]:0,*(float*)(o+0x38),*(float*)(o+0x3c),*(float*)(o+0x40));}}
  if(!eng::hd||!eng::ok||!gpu::dev||eng::scene!=SC_NONE)return false;LK;if(!loaded)LoadAll();auto it=models.find(id);if(it==models.end()||!it->second->inv.empty())return false;u32&fl=*(u32*)(o+4);
  int st=fl>>21&7;if((st&&!stages.count(id+1000))||(fl>>27&1)||*(int*)(o+0xc)>=0){falls++;return false;} // glass and frozen looks stay original
  const float*m=(float*)(o+0x14);Model*use=it->second.get();if(id>=270&&id<=273&&ter::On())if(Model*g=Grounded(id,m))use=g;Model&M=*use;const Mat&C=E_W2CLIP;float sc=sqrtf(m[3]*m[3]+m[4]*m[4]+m[5]*m[5]),r=M.rad*sc,p[3]={m[9]+m[3]*M.cy,m[10]+m[4]*M.cy,m[11]+m[5]*M.cy},c[3];for(int k=0;k<3;k++)c[k]=C.m[k]*p[0]+C.m[k+3]*p[1]+C.m[k+6]*p[2]+C.m[k+9];
  float lx=sqrtf(C.m[0]*C.m[0]+C.m[3]*C.m[3]+C.m[6]*C.m[6]),lz=sqrtf(C.m[2]*C.m[2]+C.m[5]*C.m[5]+C.m[8]*C.m[8]);if(c[2]<-r*lz){hits++;fl&=~0x80u;return true;}
  float px=r*lx/std::max(c[2],.1f)*std::min<float>(gpu::W,1920+(gpu::W-1920)*.2f)*lit::detail*.5f;const Lod*L=&M.lod.back();for(auto&l:M.lod)if(px>=l.px){L=&l;break;}
  bool k=Emit(M,o,L,nullptr);for(int s=1;s<=st;s++){if(Model*g=Stage(id,s))Emit(*g,o,&g->lod[std::min<size_t>(L-&M.lod[0],g->lod.size()-1)],nullptr);}fl&=~0x80u;return k;}
typedef void(__fastcall*Fn)(void*);static Fn oS,oM,oA,oC;
// the miracle dispenser: HD stand, then the game's own light beam (its stone part is switched off meanwhile)
static void Beam(u8*o){u8*mesh=*(u8**)(o+0x7c);u32 n=*(u32*)(mesh+0xC);u32**s=*(u32***)(mesh+0x10);if(!s||n<3||n>16)return;u32 k=*s[1];*s[1]|=1u<<13;*(u32*)(o+4)|=0x80u;oS(o);*s[1]=k;}
static void __fastcall hS(void*o){if(cit::Draw((u8*)o))return;if(!Draw((u8*)o,0))oS(o);else if(MeshId(*(void**)((u8*)o+0x7c))==558)Beam((u8*)o);} static void __fastcall hM(void*o){if(!Draw((u8*)o,1))oM(o);} static void __fastcall hA(void*o){int id=MeshId(*(void**)((u8*)o+0x7c));if(!(seen[2<<16|id]++)){float*w=(float*)((u8*)o+0x38);Log("object draw kind 2 mesh %d at %.0f %.0f %.0f",id,w[0],w[1],w[2]);}cur=(u8*)o;part=0;took=false;oA(o);cur=nullptr;} static void __fastcall hC(void*o){ctr::Enter(o);oC(o);ctr::Enter(nullptr);}
#include "damage.inl"
static float Charred(void*o){auto i=burning.find(o);return i==burning.end()||GetTickCount()-i->second.t>400?0.f:i->second.c;}
void Stats(){Log("models drawn HD %u, original instead %u",hits,falls);hits=falls=0;}
Mat Inverse(const Mat&m){return Inv(m);}Mat Times(const Mat&a,const Mat&b){return Mul(a,b);}bool Hooked(){return true;}
void Install(){cit::Install();ctr::Install();InstallDamage();bool k=eng::Hook(0x80DB30,(void*)hS,(void**)&oS,"\x83\xec\x0c\x8b\x15\x88\x1a\xea\x00",9)&&eng::Hook(0x80E550,(void*)hM,(void**)&oM,"\x83\xec\x14\xa1\x88\x1a\xea\x00",8)&&eng::Hook(0x812170,(void*)hA,(void**)&oA,"\x83\xec\x64\x53\x55",5)&&eng::Hook(0x813BA0,(void*)hC,(void**)&oC,"\x55\x8b\xec\x83\xec\x10",6)&&eng::Hook(0x80D910,(void*)hP,(void**)&oP,"\x56\x8b\xf1\x8b\x06",5)&&eng::Hook(0x80E4F0,(void*)hU,(void**)&oU,"\x56\x8b\xf1\x8b\x06",5)&&eng::Hook(0x856D40,(void*)hR,(void**)&oR,"\x83\xec\x1c\xa1\xbc\x93\xfa\x00",8)&&eng::Hook(0x84BA90,(void*)hL,(void**)&oL,"\x55\x8b\xec\x83\xec\x74",6);Log("model hooks %s",k?"installed":"FAILED");}
}
