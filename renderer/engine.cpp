// Hooks into the original engine, and the data the HD shaders need from it
#include "engine.h"
#include "light.h"
#include "options.h"
namespace eng{
Scene scene=SC_NONE;bool ok=false,hd=true,clay=false;
bool Hook(u32 at,const void*to,void**orig,const char*sig,int n){
  if(memcmp((void*)at,sig,n)){Log("hook %x: unexpected code, HD drawing off",at);return false;}
  u8*t=(u8*)VirtualAlloc(nullptr,64,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE);memcpy(t,(void*)at,n);t[n]=0xE9;*(int*)(t+n+1)=(int)(at+n)-(int)(t+n+5);*orig=t;
  DWORD o;VirtualProtect((void*)at,n,PAGE_EXECUTE_READWRITE,&o);u8*p=(u8*)at;memset(p,0x90,n);p[0]=0xE9;*(int*)(p+1)=(int)to-(int)(at+5);VirtualProtect((void*)at,n,o,&o);FlushInstructionCache(GetCurrentProcess(),p,n);return true;}
static void Poll();
struct In{Scene o;In(Scene s):o(scene){scene=s;}~In(){scene=o;}};
static void(__fastcall*oSea)(void*);static void(__cdecl*oLand)(),(__cdecl*oRefl)(),(__cdecl*oSky)();
static void __fastcall hSea(void*m){In i(SC_SEA);oSea(m);} static void __cdecl hLand(){{In i(SC_LAND);oLand();}if(ter::On()){LK;ter::Draw(false);}} static void __cdecl hRefl(){{In i(SC_REFLECT);oRefl();}if(ter::On()){LK;ter::Draw(true);}} static void __cdecl hSky(){{LK;if(gpu::dev){Poll();lit::Begin();}}In i(SC_SKY);oSky();}
// test camera: "x y z tx ty tz [hour]" in game/cam.txt overrides the view while the file exists
static float camv[6];static bool camOn=false;static void(__fastcall*oC1)(const float*,const float*);static void(__fastcall*oC2)(const float*,const float*,void*);
static void __fastcall hC1(const float*a,const float*b){if(camOn){a=camv;b=camv+3;}oC1(a,b);} static void __fastcall hC2(const float*a,const float*b,void*m){if(camOn)oC1(camv,camv+3);else oC2(a,b,m);}
static void PollCam(){FILE*f=DEVFILE("cam.txt");float hr=-1;int n=f?fscanf(f,"%f %f %f %f %f %f %f",camv,camv+1,camv+2,camv+3,camv+4,camv+5,&hr):0;camOn=n>=6;if(n==7&&hr>=0&&hr<24)((void(__stdcall*)(float))0x5E22A0)(hr);if(f)fclose(f);}
// Zoom out twice as far as each zone file allows (HD mountains block the view). The camera update reads doubled
// copies; the game's own values stay untouched, so saves don't keep doubling them.
static float ceilH=1000,ceilD=1000;
static void DoubleCeiling(){ceilH=2*G<float>(0x9CE6AC);ceilD=2*G<float>(0x9CE6A8);} // MaxHeight, MaxDistance
static void Redirect(u32 at,u32 from,const float*to){if(G<u32>(at)!=from){Log("number at %x: unexpected code",at);return;}
  DWORD o;VirtualProtect((void*)at,4,PAGE_EXECUTE_READWRITE,&o);G<u32>(at)=(u32)to;VirtualProtect((void*)at,4,o,&o);FlushInstructionCache(GetCurrentProcess(),(void*)at,4);}
// creature interaction camera: distance per size of the creature. The original value is 22.5 (one and a half times its height)
float ctrCam=27;
void Init(){Redirect(0x44AA05,0x8C7790,&ctrCam);
  DoubleCeiling();Redirect(0x45C29C,0x9CE6AC,&ceilH);Redirect(0x45C2BD,0x9CE6A8,&ceilD);
  Hook(0x819920,(void*)hC1,(void**)&oC1,"\xa0\x44\x1b\xea\x00",5);Hook(0x819F50,(void*)hC2,(void**)&oC2,"\xa0\x34\x1b\xea\x00",5);
  ok=Hook(0x879930,(void*)hSea,(void**)&oSea,"\x55\x8b\xec\x81\xec\x80\x00\x00\x00",9)
   &&Hook(0x7FF610,(void*)hLand,(void**)&oLand,"\x51\x53\xc7\x05\xa0\x9e\xea\x00\x40\x9e\xea\x00",12)
   &&Hook(0x7FF4F0,(void*)hRefl,(void**)&oRefl,"\xa1\x8c\xcd\xe9\x00",5)
   &&Hook(0x86B010,(void*)hSky,(void**)&oSky,"\x81\xec\x9c\x00\x00\x00",6);
  ter::Install();mdl::Install();lit::Install();opt::Install();
  Log("engine hooks %s",ok?"installed":"FAILED");}
struct FrameCB{float ctw[4][4];float cam[4],sun[4],scr[4],mean[8][4];};
static Com<ID3D11Buffer> fcb;static Com<ID3D11Texture2D> land;static Com<ID3D11ShaderResourceView> landV,albV,nrmV,waveV;static float mean[8][4];static u32 hash;static bool assets;
static Com<ID3D11SamplerState> wrap,clampS;
static void LoadAssets(){assets=true;
  FILE*f=fopen("Data\\HD\\ground.bin","rb");u32 hd_[3]={};if(f&&fread(hd_,4,3,f)==3){u32 n=hd_[1],N=hd_[2];fread(mean,16,n,f);
    D3D11_TEXTURE2D_DESC d={};d.Width=d.Height=N;d.ArraySize=n;d.SampleDesc.Count=1;d.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;d.MiscFlags=D3D11_RESOURCE_MISC_GENERATE_MIPS;
    Com<ID3D11Texture2D> t[2];for(int k=0;k<2;k++){d.Format=k?DXGI_FORMAT_R8G8B8A8_UNORM:DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;gpu::dev->CreateTexture2D(&d,nullptr,t[k].put());}
    int mips=1;while((N>>mips)>0)mips++;std::vector<u8> b(N*N*4);for(u32 i=0;i<n;i++)for(int k=0;k<2;k++){if(fread(b.data(),1,b.size(),f)!=b.size())Log("ground.bin is short");gpu::ctx->UpdateSubresource(t[k],i*mips,nullptr,b.data(),N*4,0);}
    gpu::dev->CreateShaderResourceView(t[0],nullptr,albV.put());gpu::dev->CreateShaderResourceView(t[1],nullptr,nrmV.put());gpu::ctx->GenerateMips(albV);gpu::ctx->GenerateMips(nrmV);Log("ground materials: %u layers %u",n,N);}
  else Log("Data\\HD\\ground.bin missing");if(f)fclose(f);
  { // tiling wave normals: many sine waves with whole periods
    const int N=512;std::vector<float> h(N*N,0.f),sx(N*N,0.f),sz(N*N,0.f);srand(7);
    for(int w=0;w<90;w++){float k=3+37.f*powf(rand()/(float)RAND_MAX,1.6f),a=(rand()/(float)RAND_MAX-.5f)*2.6f;int kx=(int)lroundf(k*cosf(a)),kz=(int)lroundf(k*sinf(a));if(!kx&&!kz)continue;float kk=sqrtf(kx*kx+kz*kz),ph=rand()*.01f,am=1.f/powf(kk,1.25f);
      std::vector<float> cx(N),snx(N);for(int x=0;x<N;x++){float p=6.2831853f*kx*x/N+ph;cx[x]=cosf(p);snx[x]=sinf(p);}
      for(int z=0;z<N;z++){float q=6.2831853f*kz*z/N,cq=cosf(q),sq=sinf(q);for(int x=0;x<N;x++){float c=cx[x]*cq-snx[x]*sq,s=snx[x]*cq+cx[x]*sq;h[z*N+x]+=am*s;sx[z*N+x]+=am*kx*c;sz[z*N+x]+=am*kz*c;}}}
    float m=0,mh=0;for(int i=0;i<N*N;i++){m+=sx[i]*sx[i]+sz[i]*sz[i];mh+=h[i]*h[i];}m=sqrtf(m/(N*N))*3.2f;mh=sqrtf(mh/(N*N))*3.f;std::vector<u8> b(N*N*4);auto q=[](float v){return(u8)std::min(255.f,std::max(0.f,(v*.5f+.5f)*255.f+.5f));};
    for(int i=0;i<N*N;i++){b[i*4]=q(sx[i]/m);b[i*4+1]=q(sz[i]/m);b[i*4+2]=q(h[i]/mh);b[i*4+3]=255;}
    D3D11_TEXTURE2D_DESC d={};d.Width=d.Height=N;d.ArraySize=1;d.SampleDesc.Count=1;d.Format=DXGI_FORMAT_R8G8B8A8_UNORM;d.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;d.MiscFlags=D3D11_RESOURCE_MISC_GENERATE_MIPS;Com<ID3D11Texture2D>t;gpu::dev->CreateTexture2D(&d,nullptr,t.put());gpu::ctx->UpdateSubresource(t,0,nullptr,b.data(),N*4,0);gpu::dev->CreateShaderResourceView(t,nullptr,waveV.put());gpu::ctx->GenerateMips(waveV);}
  D3D11_BUFFER_DESC b={sizeof(FrameCB),D3D11_USAGE_DYNAMIC,D3D11_BIND_CONSTANT_BUFFER,D3D11_CPU_ACCESS_WRITE,0,0};gpu::dev->CreateBuffer(&b,nullptr,fcb.put());
  D3D11_SAMPLER_DESC s={};s.Filter=D3D11_FILTER_ANISOTROPIC;s.MaxAnisotropy=8;s.AddressU=s.AddressV=s.AddressW=D3D11_TEXTURE_ADDRESS_WRAP;s.MaxLOD=1000;s.ComparisonFunc=D3D11_COMPARISON_NEVER;gpu::dev->CreateSamplerState(&s,wrap.put());s.Filter=D3D11_FILTER_MIN_MAG_MIP_LINEAR;s.AddressU=s.AddressV=s.AddressW=D3D11_TEXTURE_ADDRESS_CLAMP;gpu::dev->CreateSamplerState(&s,clampS.put());}
// 512x512 map of the island: height, slope x, slope z, signed distance to the shore in metres (+ = sea)
static void UpdateLand(){const int N=512;int n=G<int>(0xE9CD70);if(n<2||n>256)return;LandBlock**p=&G<LandBlock*>(0xE9C564);static std::vector<u8> alt(N*N);std::vector<u8> a(N*N,0);u32 h=2166136261u;
  for(int i=1;i<n;i++){LandBlock*b=p[i];if(!b||b->gx<0||b->gx>31||b->gz<0||b->gz>31)continue;for(int x=0;x<16;x++)for(int z=0;z<16;z++){u8 v=b->cells[x][z].alt;a[(b->gz*16+z)*N+b->gx*16+x]=v;h=(h^v)*16777619u;}h=(h^(b->gx*32+b->gz))*16777619u;}
  if(h==hash&&land)return;hash=h;alt=a;std::vector<float> d(N*N*4),D(N*N);auto A=[&](int x,int z)->float{x=std::clamp(x,0,N-1);z=std::clamp(z,0,N-1);int v=a[z*N+x];return v<=3?0.f:v*.67f;};
  for(int s=0;s<2;s++){for(int i=0;i<N*N;i++)D[i]=(a[i]<=3)==(s==1)?0.f:1e4f; // distance to sea (s=1) or to land (s=0)
    auto r=[&](int x,int z,int dx,int dz,float c){int X=x+dx,Z=z+dz;if(X<0||Z<0||X>=N||Z>=N)return;float&v=D[z*N+x];v=std::min(v,D[Z*N+X]+c);};
    for(int z=0;z<N;z++)for(int x=0;x<N;x++){r(x,z,-1,0,1);r(x,z,0,-1,1);r(x,z,-1,-1,1.414f);r(x,z,1,-1,1.414f);}for(int z=N-1;z>=0;z--)for(int x=N-1;x>=0;x--){r(x,z,1,0,1);r(x,z,0,1,1);r(x,z,1,1,1.414f);r(x,z,-1,1,1.414f);}
    for(int i=0;i<N*N;i++)d[i*4+3]+=(s?-10.f:10.f)*std::min(D[i],200.f);}
  for(int z=0;z<N;z++)for(int x=0;x<N;x++){float*o=&d[(z*N+x)*4];o[0]=A(x,z);auto R=[&](int dz){return A(x+1,z+dz)-A(x-1,z+dz);};auto C=[&](int dx){return A(x+dx,z+1)-A(x+dx,z-1);};o[1]=(R(-1)+2*R(0)+R(1))/80.f;o[2]=(C(-1)+2*C(0)+C(1))/80.f;}
  D3D11_TEXTURE2D_DESC t={};t.Width=t.Height=N;t.MipLevels=t.ArraySize=1;t.SampleDesc.Count=1;t.Format=DXGI_FORMAT_R32G32B32A32_FLOAT;t.BindFlags=D3D11_BIND_SHADER_RESOURCE;D3D11_SUBRESOURCE_DATA sd={d.data(),N*16,0};gpu::dev->CreateTexture2D(&t,&sd,land.put());gpu::dev->CreateShaderResourceView(land,nullptr,landV.put());Log("land map rebuilt, %d blocks",n-1);std::vector<float> lv(N*N);for(int i=0;i<N*N;i++)lv[i]=d[i*4];ter::Update(lv.data());}
static void Poll(){if(!assets)LoadAssets();static DWORD last=0;DWORD t=GetTickCount();if(t-last>500||!land){last=t;UpdateLand();}}
bool CamInv(float c[4][4]){const Mat&M=E_W2CLIP; // invert the affine world->clip transform
  double a=M.m[0],b=M.m[3],cc=M.m[6],d=M.m[1],e=M.m[4],f=M.m[7],g=M.m[2],h=M.m[5],i=M.m[8],det=a*(e*i-f*h)-b*(d*i-f*g)+cc*(d*h-e*g);if(!det)return false;double r=1/det;
  double I[3][3]={{(e*i-f*h)*r,(cc*h-b*i)*r,(b*f-cc*e)*r},{(f*g-d*i)*r,(a*i-cc*g)*r,(cc*d-a*f)*r},{(d*h-e*g)*r,(b*g-a*h)*r,(a*e-b*d)*r}};
  for(int y=0;y<3;y++){for(int x=0;x<3;x++)c[y][x]=(float)I[y][x];c[y][3]=-(float)(I[y][0]*M.m[9]+I[y][1]*M.m[10]+I[y][2]*M.m[11]);}return true;}
static void Bind(ID3D11ShaderResourceView*grab){static u32 fr=0;Poll();
  FrameCB c={};float n=E_NEAR;if(!CamInv(c.ctw))return;
  memcpy(c.cam,E_CAM,12);c.cam[3]=n;float*s=E_SUN,l=sqrtf(s[0]*s[0]+s[1]*s[1]+s[2]*s[2]),sg=s[1]<0?-1.f:1.f;if(l>0)for(int k=0;k<3;k++)c.sun[k]=s[k]/l*sg;else c.sun[1]=1;memcpy(c.sun,lit::T.dir,12);c.sun[3]=(GetTickCount()%3600000)*.001f;c.scr[0]=gpu::W;c.scr[1]=gpu::H;c.scr[2]=ter::On();memcpy(c.mean,mean,sizeof mean);
  D3D11_MAPPED_SUBRESOURCE m;gpu::ctx->Map(fcb,0,D3D11_MAP_WRITE_DISCARD,0,&m);memcpy(m.pData,&c,sizeof c);gpu::ctx->Unmap(fcb,0);
  if(!(fr++%3000))Log("cam %.1f %.1f %.1f near %.3f sun %.2f %.2f %.2f",c.cam[0],c.cam[1],c.cam[2],n,s[0],s[1],s[2]);
  ID3D11Buffer*B=fcb;gpu::ctx->VSSetConstantBuffers(1,1,&B);gpu::ctx->PSSetConstantBuffers(1,1,&B);ID3D11ShaderResourceView*v[5]={grab,landV,albV,nrmV,waveV};gpu::ctx->PSSetShaderResources(3,5,v);ID3D11SamplerState*S[2]={wrap,clampS};gpu::ctx->PSSetSamplers(3,2,S);}
void BindSea(){Bind(gpu::Grab());ter::BindMaps();}
void BindLand(){Bind(nullptr);}
void BindFrame(){Bind(nullptr);}
void Tick(){static u32 n=0;if(!(n++%15))PollCam();DoubleCeiling();static bool was=false;bool k=GetAsyncKeyState(VK_OEM_3)&0x8000;if(k&&!was){hd=!hd;lit::Toggled();Log("HD %d",hd);}was=k;static bool w2=false;k=GetAsyncKeyState(VK_F12)&0x8000;if(k&&!w2){if(GetAsyncKeyState(VK_SHIFT)&0x8000)clay=!clay;else lit::QualityNext();}w2=k;}
}
