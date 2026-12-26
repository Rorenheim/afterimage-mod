// Sky, sun, moon, stars, clouds, weather of the day
#include "light.h"
namespace lit{
static Pic lut,csh,cl[2],dom;static Com<ID3D11Texture3D> n3t;static Com<ID3D11ShaderResourceView> n3v;static Com<ID3D11PixelShader> plut,pnoi,pcld,pdom,pcsh,pskd;static bool ok,noise;static u32 fr,cw,ch;static int ci;
void SkyReload(){auto P=[&](const char*n,Com<ID3D11PixelShader>&o){if(auto b=gpu::Comp(n,"ps_5_0"))gpu::dev->CreatePixelShader(b->GetBufferPointer(),b->GetBufferSize(),nullptr,o.put());};P("plut",plut);P("pnoi",pnoi);P("pcld",pcld);P("pdom",pdom);P("pcsh",pcsh);P("pskd",pskd);ok=plut&&pnoi&&pcld&&pdom&&pcsh&&pskd;noise=false;Log("sky shaders %s",ok?"ready":"FAILED");}
void SkyResize(u32 w,u32 h){int q=quality?2:3;cw=(w+q-1)/q;ch=(h+q-1)/q;for(auto&c:cl)c=Mk(cw,ch,DXGI_FORMAT_R16G16B16A16_FLOAT);T.prev[3][3]=0;}
static float h1(u32 n){n=(n<<13)^n;n=n*(n*n*15731+789221)+1376312589;return (n&0xffffff)/16777216.f;}
static float ss(float a,float b,float x){x=std::clamp((x-a)/(b-a),0.f,1.f);return x*x*(3-2*x);}
// every day has its own look; rain, snow and storms come only from the game
void Weather(){float h=*(float*)0xBF3380,rise=G<float>(0xFA269C);if(!(rise>1&&rise<11))rise=6;static float lh=-1;static int day=GetTickCount()/60000+5;if(lh>=0&&h<lh-12)day++;if(lh>=0&&h>lh+12)day--;lh=h;
  static const float K[5][3]={{.24f,1.f,.3f},{.44f,1.1f,.45f},{.34f,3.2f,.7f},{.80f,1.9f,.6f},{.40f,1.5f,1.2f}};auto kind=[](int d){float r=h1(d);return r<.30f?0:r<.62f?1:r<.75f?2:r<.87f?3:4;};
  float y=day+h/24-.917f;int i=(int)floorf(y);float f=ss(0,.17f,y-i);const float*a=K[kind(i)],*b=K[kind(i+1)];float w[3];for(int k=0;k<3;k++)w[k]=a[k]+(b[k]-a[k])*f;
  float ov=std::max(std::clamp(G<float>(0xFA2754),0.f,1.f),localSky*.85f),ev=std::clamp(T.gnd[3]-1,0.f,1.f),dk=std::min(1.f,ov+.45f*ev);u8*am=(u8*)0xEDC348;float rain=std::max(std::min((signed char)am[1]/50.f,1.f),localRain);
  w[0]=std::max(w[0]+(.96f-w[0])*ov,.62f*ev);w[1]+=2.5f*ov;float mt=ss(rise-2.5f,rise-.3f,h)*(1-ss(rise+1.2f,rise+3.8f,h))+.35f*ss(24-rise-.5f,24-rise+1,h);w[2]*=mt*(1-.6f*ov);
  static u32 lt=0;u32 now=GetTickCount();float dt=std::min((now-lt)*.001f,.2f);lt=now;static float wet=0;wet+=(rain-wet)*std::min(1.f,dt*(rain>wet?.4f:.03f));static float wx[3]={-1};if(wx[0]<0)memcpy(wx,w,12);for(int k=0;k<3;k++)wx[k]+=(w[k]-wx[k])*std::min(1.f,dt*1.2f);
  T.wx[0]=wx[0];T.wx[1]=wx[1];T.wx[2]=wx[2];T.wx[3]=wet;T.mode[2]=dk;float mp=G<float>(0xFA2724);T.mode[3]=mp/6.2831853f+.5f; // the game counts from full moon
  static float ox=0,oz=0;ox+=dt*11;oz+=dt*5;T.wind[0]=ox;T.wind[1]=oz;T.wind[3]=std::clamp(G<int>(0xFA2768)/255.f,0.f,1.f);
  static u32 n=0;static float q[6];static bool man=false;if(n++%20==0){man=false;if(FILE*f=DEVFILE("wx.txt")){man=fscanf(f,"%f %f %f %f %f %f",q,q+1,q+2,q+3,q+4,q+5)==6;fclose(f);}}if(man){memcpy(T.wx,q,16);T.mode[2]=q[4];T.gnd[3]=q[5];} // tests
  float c=ss(.55f,.95f,T.wx[0]),e=std::clamp(T.gnd[3]-1,0.f,1.f),l=(T.sky[0]+T.sky[1]*2+T.sky[2])*.25f;float d=T.mode[2],cz=ss(.45f,.95f,T.wx[0])*std::max(T.dir[1],0.f)*.26f*(1-.45f*d);for(int k=0;k<3;k++)T.sky[k]+=T.col[k]*cz;for(int k=0;k<3;k++){static const float er[3]={.86f,.72f,.62f},es[3]={.85f,.62f,.46f};T.sky[k]=(T.sky[k]+(l-T.sky[k])*c*.6f)*(1-.30f*d)*(1+(er[k]-1)*e)+T.wind[3]*.5f;T.col[k]*=(1-.35f*d)*(1+(es[k]-1)*e);T.gnd[k]=T.sky[k]*.35f+T.col[k]*std::max(T.dir[1],0.f)*.10f;}
  // the eye gets used to the light
  auto L=[](const float*c){return c[0]*.25f+c[1]*.6f+c[2]*.15f;};float lm=L(T.col)*std::max(T.dir[1],0.f)*(1-.6f*c)+L(T.sky),want=std::max(.43f*powf(2.3f/std::max(lm,.05f),.40f),(.47f+1.35f*T.col[3])*ss(.2f,.8f,T.col[3]));static float ex=0;if(ex<=0)ex=want;ex+=(want-ex)*std::min(1.f,dt*1.4f);T.sky[3]=ex;T.misc[1]=.80f/ex;}
void SkyTargets(){auto Bl=[&](u32 s,ID3D11ShaderResourceView*v){gpu::ctx->PSSetShaderResources(s,1,&v);};Bl(28,lut.v);Bl(29,n3v);Bl(30,csh.v);Bl(31,cl[ci].v);Bl(32,dom.v);}
bool SkyOn(){return ok;}
void SkyDraw(ID3D11RenderTargetView*out,u32 w,u32 h){if(!ok)return;auto*c=gpu::ctx;ID3D11ShaderResourceView*z[6]={};c->PSSetShaderResources(28,6,z);
  if(!lut.r){lut=Mk(256,128,DXGI_FORMAT_R16G16B16A16_FLOAT);csh=Mk(512,512,DXGI_FORMAT_R16_FLOAT);dom=Mk(256,128,DXGI_FORMAT_R16G16B16A16_FLOAT);D3D11_TEXTURE3D_DESC d={128,128,128,0,DXGI_FORMAT_R8G8B8A8_UNORM,D3D11_USAGE_DEFAULT,D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE,0,D3D11_RESOURCE_MISC_GENERATE_MIPS};gpu::dev->CreateTexture3D(&d,nullptr,n3t.put());gpu::dev->CreateShaderResourceView(n3t,nullptr,n3v.put());}
  if(!noise){noise=true;for(int i=0;i<128;i++){D3D11_RENDER_TARGET_VIEW_DESC d={};d.Format=DXGI_FORMAT_R8G8B8A8_UNORM;d.ViewDimension=D3D11_RTV_DIMENSION_TEXTURE3D;d.Texture3D.FirstWSlice=i;d.Texture3D.WSize=1;Com<ID3D11RenderTargetView> r;gpu::dev->CreateRenderTargetView(n3t,&d,r.put());T.mode[1]=i;Upload();Pass(pnoi,r,128,128,{});}c->GenerateMips(n3v);}
  T.mode[1]=fr++%1024;Upload();auto B=[&](u32 s,ID3D11ShaderResourceView*v){c->PSSetShaderResources(s,1,&v);};B(29,n3v);Pass(plut,lut.r,256,128,{});B(28,lut.v);Pass(pcsh,csh.r,512,512,{});B(30,csh.v);Pass(pdom,dom.r,256,128,{});B(32,dom.v);int p=ci;ci^=1;B(31,nullptr);Pass(pcld,cl[ci].r,cw,ch,{cl[p].v});B(31,cl[ci].v);Pass(pskd,out,w,h,{});memcpy(T.prev,T.inv,48);T.prev[3][3]=1;}
}
