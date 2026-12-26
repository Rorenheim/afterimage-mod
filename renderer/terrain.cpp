// HD island: height map shared by the GPU mesh and the game's own ground queries
#include "engine.h"
#include "light.h"
#include <string>
namespace grs{void Draw();}
namespace ter{
static const int N=4096,LEAF=64,LV=7;static const float CS=1.25f;static std::vector<u16> H;static std::vector<float> stored,delta;static bool on=false,hasDelta=false;static std::string name;
static Com<ID3D11ShaderResourceView> hV,dV,aV;static Com<ID3D11RenderTargetView> aR;static Com<ID3D11Texture2D> dT;static Com<ID3D11Buffer> gv,gi,inst,cb;static u32 gin;
static float mx[LV][64*64];
bool On(){return on&&eng::hd&&eng::ok;}
static inline float D(float v){return v*(512.f/65535.f)-64.f;}
float Height(float x,float z){float a=std::clamp(x/CS,0.f,N-1.001f),b=std::clamp(z/CS,0.f,N-1.001f);int i=(int)a,j=(int)b;float fx=a-i,fz=b-j;const u16*p=&H[j*N+i];float h=D((p[0]*(1-fx)+p[1]*fx)*(1-fz)+(p[N]*(1-fx)+p[N+1]*fx)*fz);
  if(hasDelta){a=std::clamp(x/10,0.f,510.99f);b=std::clamp(z/10,0.f,510.99f);i=(int)a;j=(int)b;fx=a-i;fz=b-j;const float*q=&delta[j*512+i];h+=(q[0]*(1-fx)+q[1]*fx)*(1-fz)+(q[512]*(1-fx)+q[513]*fx)*fz;}return h;}
static Com<ID3D11Texture2D> Tex(u32 w,DXGI_FORMAT f,bool mips,bool rt){D3D11_TEXTURE2D_DESC d={};d.Width=d.Height=w;d.MipLevels=mips?0:1;d.ArraySize=1;d.Format=f;d.SampleDesc.Count=1;d.BindFlags=D3D11_BIND_SHADER_RESOURCE|(rt||mips?D3D11_BIND_RENDER_TARGET:0);d.MiscFlags=mips?D3D11_RESOURCE_MISC_GENERATE_MIPS:0;Com<ID3D11Texture2D> t;HRESULT h=gpu::dev->CreateTexture2D(&d,nullptr,t.put());if(FAILED(h))Log("terrain texture %u: %08lx",w,h);return t;}
static void Grid(){std::vector<float> v;std::vector<u16> ix;for(int z=0;z<=LEAF;z++)for(int x=0;x<=LEAF;x++){v.push_back(x);v.push_back(z);}for(int z=0;z<LEAF;z++)for(int x=0;x<LEAF;x++){u16 a=z*(LEAF+1)+x,b=a+1,c=a+LEAF+1,d=c+1;u16 t[6]={a,c,b,b,c,d};ix.insert(ix.end(),t,t+6);}gin=ix.size();
  D3D11_BUFFER_DESC b={(u32)v.size()*4,D3D11_USAGE_IMMUTABLE,D3D11_BIND_VERTEX_BUFFER,0,0,0};D3D11_SUBRESOURCE_DATA s={v.data()};gpu::dev->CreateBuffer(&b,&s,gv.put());b.ByteWidth=ix.size()*2;b.BindFlags=D3D11_BIND_INDEX_BUFFER;s.pSysMem=ix.data();gpu::dev->CreateBuffer(&b,&s,gi.put());
  b={16*2048,D3D11_USAGE_DYNAMIC,D3D11_BIND_VERTEX_BUFFER,D3D11_CPU_ACCESS_WRITE,0,0};gpu::dev->CreateBuffer(&b,nullptr,inst.put());b={128,D3D11_USAGE_DYNAMIC,D3D11_BIND_CONSTANT_BUFFER,D3D11_CPU_ACCESS_WRITE,0,0};gpu::dev->CreateBuffer(&b,nullptr,cb.put());}
static bool Load(const std::string&n){lit::LoadMap(n);FILE*f=fopen(("Data\\HD\\"+n+".hgt").c_str(),"rb");if(!f){Log("no HD height map for %s",n.c_str());return false;}char m[4];int w;float c[2];fread(m,1,4,f);fread(&w,4,1,f);fread(c,4,2,f);if(memcmp(m,"BWH1",4)||w!=N){fclose(f);return false;}
  H.resize(N*N);bool k=fread(H.data(),2,N*N,f)==(size_t)N*N;std::vector<u16> o(512*512);k&=fread(o.data(),2,o.size(),f)==o.size();fclose(f);if(!k)return false;stored.resize(o.size());for(size_t i=0;i<o.size();i++)stored[i]=D(o[i]);
  auto t=Tex(N,DXGI_FORMAT_R16_UNORM,true,true);gpu::ctx->UpdateSubresource(t,0,nullptr,H.data(),N*2,0);gpu::dev->CreateShaderResourceView(t,nullptr,hV.put());gpu::ctx->GenerateMips(hV);
  dT=Tex(512,DXGI_FORMAT_R32_FLOAT,false,false);gpu::dev->CreateShaderResourceView(dT,nullptr,dV.put());
  if(!aV){auto a=Tex(8192,DXGI_FORMAT_R8G8B8A8_UNORM,true,true);gpu::dev->CreateShaderResourceView(a,nullptr,aV.put());D3D11_RENDER_TARGET_VIEW_DESC r={};r.Format=DXGI_FORMAT_R8G8B8A8_UNORM;r.ViewDimension=D3D11_RTV_DIMENSION_TEXTURE2D;gpu::dev->CreateRenderTargetView(a,&r,aR.put());Grid();}
  float sand[4]={.50f,.46f,.36f,1};gpu::ctx->ClearRenderTargetView(aR,sand);
  for(int z=0;z<64;z++)for(int x=0;x<64;x++){u16 v=0;for(int j=0;j<=64;j++)for(int i=0;i<=64;i++)v=std::max(v,H[std::min(N-1,z*64+j)*N+std::min(N-1,x*64+i)]);mx[0][z*64+x]=D(v);}
  for(int l=1;l<LV;l++){int n=64>>l;for(int z=0;z<n;z++)for(int x=0;x<n;x++){float*q=mx[l-1];int m=n*2;mx[l][z*n+x]=std::max({q[z*2*m+x*2],q[z*2*m+x*2+1],q[(z*2+1)*m+x*2],q[(z*2+1)*m+x*2+1]});}}
  Log("HD island %s loaded",n.c_str());return true;}
// live: the game's current heights, 512x512, row = z. Called twice a second by the land map code
void Update(const float*live){char b[256]={};strncpy(b,&G<char>(0xE9C0B8),255);std::string n=b;size_t s=n.find_last_of("\\/");if(s!=n.npos)n=n.substr(s+1);s=n.find('.');if(s!=n.npos)n.resize(s);
  if(n!=name){name=n;on=Load(n);}if(!on&&stored.empty())return;if(stored.empty())return;
  int bad=0,land=0;hasDelta=false;delta.resize(512*512);for(int i=0;i<512*512;i++){float d=live[i]-stored[i];if(live[i]>0||stored[i]>0)land++;if(fabsf(d)<.1f)d=0;else{bad++;hasDelta=true;}delta[i]=d;}
  if(land&&bad*3>land){if(on)Log("HD island does not match this land (%d of %d), off",bad,land);on=false;return;}
  if(bad)Log("land changed by the game at %d points",bad);if(!H.empty()&&dT){on=true;gpu::ctx->UpdateSubresource(dT,0,nullptr,delta.data(),512*4,0);}}

static float I4[2048][4];static u32 ni;static float pl[4][4];static bool mir;
static void Node(int l,int x,int z){int n=64>>l;float sz=80.f*(1<<l),top=mx[l][z*n+x]+(hasDelta?20:0);if(top<=0&&!hasDelta)return;float x0=x*sz,z0=z*sz,y0=mir?-top:-1.f,y1=mir?1.f:top;
  for(auto&p:pl){float d=p[3]+(p[0]>0?x0+sz:x0)*p[0]+(p[1]>0?y1:y0)*p[1]+(p[2]>0?z0+sz:z0)*p[2];if(d<0)return;}
  const float*c=E_CAM;float dx=std::max({x0-c[0],0.f,c[0]-x0-sz}),dy=std::max({y0-c[1],0.f,c[1]-y1}),dz=std::max({z0-c[2],0.f,c[2]-z0-sz}),d2=dx*dx+dy*dy+dz*dz,r=sz*2.2f*(mir?.6f:1.f);
  if(l&&d2<r*r){int f=(c[0]>x0+sz*.5f?1:0)|(c[2]>z0+sz*.5f?2:0);for(int k=0;k<4;k++){int i=k^f;Node(l-1,x*2+(i&1),z*2+(i>>1));}return;}if(ni<2048){float*o=I4[ni++];o[0]=x0;o[1]=z0;o[2]=sz;o[3]=l;}}
void Fill(CB&c,bool mirror){c={};const Mat&M=E_W2CLIP;for(int k=0;k<3;k++)for(int j=0;j<4;j++)c.clip[k][j]=M.m[j*3+k];c.clip[3][0]=E_NEAR;u32 q=G<u32>(0xEDD90C+255*4);for(int k=0;k<3;k++)c.light[k]=((q>>(16-8*k))&255)/255.f;
  c.fog[0]=G<float>(0xC37220);c.fog[1]=G<float>(0xC37224);c.fog[2]=G<int>(0xC37228)/256.f;c.fog[3]=G<int>(0xC37204)!=0;for(int k=0;k<3;k++)c.fogc[k]=G<float>(0xC37214+4*k)/255.f;c.opt[0]=mirror?-1.f:1.f;c.opt[1]=eng::clay;c.opt[2]=1.f/gpu::W;c.opt[3]=1.f/gpu::H;}
// vortices: the game marks the solid ground around them before it draws the land. The mark is kept here for one picture
static Com<ID3D11ShaderResourceView> oV;static Com<ID3D11RenderTargetView> oR;static bool holed=true;
static void ClearHole(){if(!oR){auto t=Tex(4096,DXGI_FORMAT_R8_UNORM,false,true);if(!t)return;gpu::dev->CreateShaderResourceView(t,nullptr,oV.put());gpu::dev->CreateRenderTargetView(t,nullptr,oR.put());holed=true;}if(!holed)return;ID3D11ShaderResourceView*n=nullptr;gpu::ctx->PSSetShaderResources(40,1,&n);gpu::ctx->VSSetShaderResources(40,1,&n);float one[4]={1,1,1,1};gpu::ctx->ClearRenderTargetView(oR,one);holed=false;}
ID3D11RenderTargetView*Hole(){if(!oR)ClearHole();holed=true;ID3D11ShaderResourceView*n=nullptr;gpu::ctx->PSSetShaderResources(40,1,&n);gpu::ctx->VSSetShaderResources(40,1,&n);return oR;}
void Draw(bool mirror){if(!oR)ClearHole();if(!mirror){mdl::Debris();mdl::DamageTick();}mir=mirror;ni=0;const Mat&M=E_W2CLIP;for(int i=0;i<4;i++){float s=i&1?-1.f:1.f;int k=i>>1;for(int j=0;j<4;j++)pl[i][j]=M.m[j*3+2]+s*M.m[j*3+k];}Node(LV-1,0,0);if(!ni)return;
  D3D11_MAPPED_SUBRESOURCE m;gpu::ctx->Map(inst,0,D3D11_MAP_WRITE_DISCARD,0,&m);memcpy(m.pData,I4,ni*16);gpu::ctx->Unmap(inst,0);
  CB c;Fill(c,mirror);
  gpu::ctx->Map(cb,0,D3D11_MAP_WRITE_DISCARD,0,&m);memcpy(m.pData,&c,sizeof c);gpu::ctx->Unmap(cb,0);
  eng::BindLand();static u32 fr=0;if(fr++%12==0||fr<60)gpu::ctx->GenerateMips(aV);BindMaps();ID3D11Buffer*B=cb;gpu::ctx->VSSetConstantBuffers(2,1,&B);gpu::ctx->PSSetConstantBuffers(2,1,&B);
  gpu::Terrain(gv,gi,inst,gin,ni,mirror);if(!mirror){grs::Draw();ClearHole();}}
void BindMaps(){ID3D11ShaderResourceView*v[3]={aV,hV,dV};gpu::ctx->PSSetShaderResources(8,3,v);gpu::ctx->VSSetShaderResources(8,3,v);ID3D11ShaderResourceView*o=oV;gpu::ctx->PSSetShaderResources(40,1,&o);gpu::ctx->VSSetShaderResources(40,1,&o);}
ID3D11RenderTargetView*Atlas(){ID3D11ShaderResourceView*n=nullptr;gpu::ctx->PSSetShaderResources(8,1,&n);gpu::ctx->VSSetShaderResources(8,1,&n);return aR;}
// ---- the game's ground queries
static float(__fastcall*oAlt)(const int*);static float(__fastcall*oAltC)(const int*,u32*,u32*);static void(__fastcall*oNrm)(const int*,float*);static int(__stdcall*oRay)(float,float,float,float,float,float);
static inline float WX(int v){return v*(10.f/65536);}
static float __fastcall hAlt(const int*c){if(!On())return oAlt(c);return std::max(0.f,Height(WX(c[0]),WX(c[1])));}
static float __fastcall hAltC(const int*c,u32*a,u32*b){float r=oAltC(c,a,b);return On()?std::max(0.f,Height(WX(c[0]),WX(c[1]))):r;}
static void __fastcall hNrm(const int*c,float*o){oNrm(c,o);if(!On())return;float x=WX(c[0]),z=WX(c[1]),e=2.5f,a=(Height(x+e,z)-Height(x-e,z))/(2*e),b=(Height(x,z+e)-Height(x,z-e))/(2*e),l=1/sqrtf(a*a+b*b+1),s=o[1]<0?-1.f:1.f;o[0]=-a*l*s;o[1]=l*s;o[2]=-b*l*s;}
static int __stdcall hRay(float ax,float az,float ay,float bx,float bz,float by){if(!On())return oRay(ax,az,ay,bx,bz,by);float u=E_HUNIT;u=u<0?-u:u;float p[3]={ax*10,ay*u,az*10},d[3]={(bx-ax)*10,(by-ay)*u,(bz-az)*10},L=sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]);if(L<1e-4f)return 0;for(float&v:d)v/=L;
  float t=0,pt=0;for(int i=0;i<6000&&t<9000;i++){float x=p[0]+d[0]*t,y=p[1]+d[1]*t,z=p[2]+d[2]*t;if(y<0&&d[1]<=0)return 0;bool in=x>0&&z>0&&x<5119&&z<5119;if(y>300&&d[1]>=0)return 0;float h=in?std::max(0.f,Height(x,z)):0;
    if(in&&h>0&&y<h){float a=pt,b=t;for(int k=0;k<12;k++){float q=(a+b)/2;if(p[1]+d[1]*q<Height(p[0]+d[0]*q,p[2]+d[2]*q))b=q;else a=q;}G<float>(0xE9CD80)=(p[0]+d[0]*b)/10;G<float>(0xE9CD84)=(p[2]+d[2]*b)/10;return 1;}pt=t;t+=std::max(.8f,(y-h)*.3f);}return 0;}
// the old "big forest" sheets are moulded to the original hills; models.cpp sets their HD trees on the new ground, so without HD forest models they stay hidden (0x438F60 is a plain jump to MultiMapFixed::Draw)
static void __fastcall hForest(void*o,void*){static const bool have=GetFileAttributesA("Data\\HD\\models\\270.hdm")!=INVALID_FILE_ATTRIBUTES;if(!On()||have)((void(__thiscall*)(void*))0x518090)(o);}
static void HideForests(){u8*c=(u8*)0x438F60;static const u8 sig[5]={0xe9,0x2b,0xf1,0x0d,0};if(memcmp(c,sig,5)){Log("big forest code not found");return;}DWORD o;VirtualProtect(c,5,PAGE_EXECUTE_READWRITE,&o);*(u32*)(c+1)=(u32)(void*)hForest-0x438F65;VirtualProtect(c,5,o,&o);FlushInstructionCache(GetCurrentProcess(),c,5);Log("big forest hook installed");}
void Install(){HideForests();bool k=eng::Hook(0x803090,(void*)hAlt,(void**)&oAlt,"\x51\x53\x56\x8b\xf1",5)&&eng::Hook(0x803340,(void*)hAltC,(void**)&oAltC,"\x53\x55\x56\x57\x66\x8b\x79\x02",8)&&eng::Hook(0x803630,(void*)hNrm,(void**)&oNrm,"\x55\x8b\xec\x83\xec\x30",6)&&eng::Hook(0x802680,(void*)hRay,(void**)&oRay,"\x83\xec\x2c\xd9\x05\xd8\xfe\x8f\x00",9);Log("ground hooks %s",k?"installed":"FAILED");}
}
