#include "dx.h"
int Bpp(Fmt f){switch(f){case F_X8888:case F_A8888:case F_Z:return 4;case F_4444:case F_555:case F_565:return 2;default:return 0;}}
static u32 BlockBytes(Fmt f){return f==F_DXT1?8:16;}
u32 RowBytes(Fmt f,u32 w){int b=Bpp(f);return b?((w*b+3)&~3u):std::max(1u,(w+3)/4)*BlockBytes(f);}
u32 ImgBytes(Fmt f,u32 w,u32 h){return Bpp(f)?RowBytes(f,w)*h:RowBytes(f,w)*std::max(1u,(h+3)/4);}
void PF(Fmt f,DDPIXELFORMAT& p){memset(&p,0,sizeof p);p.dwSize=sizeof p;auto rgb=[&](u32 n,u32 r,u32 g,u32 b,u32 a){p.dwFlags=DDPF_RGB|(a?DDPF_ALPHAPIXELS:0);p.dwRGBBitCount=n;p.dwRBitMask=r;p.dwGBitMask=g;p.dwBBitMask=b;p.dwRGBAlphaBitMask=a;};
  switch(f){case F_X8888:rgb(32,0xff0000,0xff00,0xff,0);break;case F_A8888:rgb(32,0xff0000,0xff00,0xff,0xff000000);break;case F_4444:rgb(16,0xf00,0xf0,0xf,0xf000);break;
  case F_555:rgb(16,0x7c00,0x3e0,0x1f,0);break;case F_565:rgb(16,0xf800,0x7e0,0x1f,0);break;case F_Z:p.dwFlags=DDPF_ZBUFFER;p.dwZBufferBitDepth=32;p.dwZBitMask=0xffffffff;break;
  default:p.dwFlags=DDPF_FOURCC;p.dwFourCC=f==F_DXT1?MAKEFOURCC('D','X','T','1'):f==F_DXT3?MAKEFOURCC('D','X','T','3'):MAKEFOURCC('D','X','T','5');}}
Fmt FromPF(const DDPIXELFORMAT& p){if(p.dwFlags&DDPF_ZBUFFER)return F_Z;if(p.dwFlags&DDPF_FOURCC){u32 c=p.dwFourCC>>24;return c=='1'?F_DXT1:c=='5'?F_DXT5:F_DXT3;}
  if(p.dwRGBBitCount==16){if(p.dwRGBAlphaBitMask)return F_4444;return p.dwGBitMask==0x7e0?F_565:F_555;}return p.dwRGBAlphaBitMask?F_A8888:F_X8888;}
static inline u32 mk(u32 r,u32 g,u32 b,u32 a){return r|(g<<8)|(b<<16)|(a<<24);}
static inline u32 x5(u32 v){return(v<<3)|(v>>2);} static inline u32 x6(u32 v){return(v<<2)|(v>>4);}
static void Bc(Fmt f,const u8* s,u32 o[16]){u8 al[16];memset(al,255,16);const u8* c=s;
  if(f==F_DXT3){for(int i=0;i<16;i++)al[i]=((s[i/2]>>((i&1)*4))&15)*17;c+=8;}
  if(f==F_DXT5){u8 a[8]={s[0],s[1]};if(a[0]>a[1])for(int i=1;i<7;i++)a[i+1]=((7-i)*a[0]+i*a[1])/7;else{for(int i=1;i<5;i++)a[i+1]=((5-i)*a[0]+i*a[1])/5;a[6]=0;a[7]=255;}
    uint64_t b=0;memcpy(&b,s+2,6);for(int i=0;i<16;i++)al[i]=a[(b>>(3*i))&7];c+=8;}
  u16 c0,c1;u32 ix;memcpy(&c0,c,2);memcpy(&c1,c+2,2);memcpy(&ix,c+4,4);u32 r[4],g[4],b[4],k=255;
  r[0]=x5(c0>>11);g[0]=x6((c0>>5)&63);b[0]=x5(c0&31);r[1]=x5(c1>>11);g[1]=x6((c1>>5)&63);b[1]=x5(c1&31);
  if(c0>c1||f!=F_DXT1){r[2]=(2*r[0]+r[1])/3;g[2]=(2*g[0]+g[1])/3;b[2]=(2*b[0]+b[1])/3;r[3]=(r[0]+2*r[1])/3;g[3]=(g[0]+2*g[1])/3;b[3]=(b[0]+2*b[1])/3;}
  else{r[2]=(r[0]+r[1])/2;g[2]=(g[0]+g[1])/2;b[2]=(b[0]+b[1])/2;r[3]=g[3]=b[3]=0;k=0;}
  for(int i=0;i<16;i++){int j=(ix>>(2*i))&3;o[i]=mk(r[j],g[j],b[j],j==3&&!k?0:al[i]);}}
void ToRGBA(Fmt f,u32 w,u32 h,const u8* s,u32* d){u32 p=RowBytes(f,w);
  if(!Bpp(f)){u32 bb=BlockBytes(f);for(u32 y=0;y<h;y+=4)for(u32 x=0;x<w;x+=4){u32 o[16];Bc(f,s+(y/4)*p+(x/4)*bb,o);for(u32 j=0;j<4&&y+j<h;j++)for(u32 i=0;i<4&&x+i<w;i++)d[(y+j)*w+x+i]=o[j*4+i];}return;}
  for(u32 y=0;y<h;y++,d+=w){const u8* r=s+y*p;const u16* q=(const u16*)r;const u32* z=(const u32*)r;for(u32 x=0;x<w;x++)switch(f){
    case F_4444:{u32 v=q[x];d[x]=mk(((v>>8)&15)*17,((v>>4)&15)*17,(v&15)*17,(v>>12)*17);break;}
    case F_555:{u32 v=q[x];d[x]=mk(x5((v>>10)&31),x5((v>>5)&31),x5(v&31),255);break;}
    case F_565:{u32 v=q[x];d[x]=mk(x5(v>>11),x6((v>>5)&63),x5(v&31),255);break;}
    default:{u32 v=z[x];d[x]=mk((v>>16)&255,(v>>8)&255,v&255,f==F_A8888?v>>24:255);}}}}
static void EncBc(Fmt f,const u32 px[16],u8* o){int lo=0,hi=0,ml=1<<30,mh=-1;bool tr=false;
  for(int i=0;i<16;i++){u32 v=px[i];if(f==F_DXT1&&(v>>24)<128){tr=true;continue;}int l=(v&255)*2+((v>>8)&255)*5+((v>>16)&255);if(l<ml){ml=l;lo=i;}if(l>mh){mh=l;hi=i;}}
  auto e=[](u32 v){return(u16)(((v&255)>>3)<<11|(((v>>8)&255)>>2)<<5|(((v>>16)&255)>>3));};u16 a=mh<0?0:e(px[hi]),b=mh<0?0:e(px[lo]);
  if(f==F_DXT3){for(int i=0;i<8;i++)o[i]=(px[i*2]>>28)|((px[i*2+1]>>28)<<4);o+=8;}
  if(tr?a>b:a<b)std::swap(a,b);memcpy(o,&a,2);memcpy(o+2,&b,2);memset(o+4,0,4);u8 t[16]={};if(f==F_DXT3){}u8 blk[16]={};memcpy(blk,o,8);u32 pal[16];
  u32 best=0;for(int i=0;i<16;i++){if(tr&&(px[i]>>24)<128){best|=3u<<(2*i);continue;}int bd=1<<30,bj=0;for(int j=0;j<4;j++){if(tr&&j==3)break;u32 ix=j*0x55555555u;memcpy(blk+4,&ix,4);if(f==F_DXT3){memcpy(t+8,blk,8);Bc(F_DXT3,t,pal);}else Bc(F_DXT1,blk,pal);
    int dr=(int)(pal[0]&255)-(int)(px[i]&255),dg=(int)((pal[0]>>8)&255)-(int)((px[i]>>8)&255),db=(int)((pal[0]>>16)&255)-(int)((px[i]>>16)&255);int q=dr*dr*2+dg*dg*4+db*db;if(q<bd){bd=q;bj=j;}}best|=(u32)bj<<(2*i);}
  memcpy(o+4,&best,4);}
void FromRGBA(Fmt f,u32 w,u32 h,const u32* s,u8* d){u32 p=RowBytes(f,w);
  if(!Bpp(f)){u32 bb=BlockBytes(f);Fmt g=f==F_DXT5?F_DXT3:f;for(u32 y=0;y<h;y+=4)for(u32 x=0;x<w;x+=4){u32 o[16];for(int j=0;j<16;j++)o[j]=s[std::min(y+j/4,h-1)*w+std::min(x+j%4,w-1)];EncBc(g,o,d+(y/4)*p+(x/4)*bb);}return;}
  for(u32 y=0;y<h;y++,s+=w){u16* q=(u16*)(d+y*p);u32* z=(u32*)(d+y*p);for(u32 x=0;x<w;x++){u32 v=s[x],r=v&255,g=(v>>8)&255,b=(v>>16)&255,a=v>>24;switch(f){
    case F_4444:q[x]=(a>>4)<<12|(r>>4)<<8|(g>>4)<<4|b>>4;break;case F_555:q[x]=(r>>3)<<10|(g>>3)<<5|b>>3;break;case F_565:q[x]=(r>>3)<<11|(g>>2)<<5|b>>3;break;
    default:z[x]=(f==F_A8888?a<<24:0)|r<<16|g<<8|b;}}}}
ImgP Convert(const ImgP& s,Fmt f,u32 w,u32 h){auto o=std::make_shared<Img>(f,w,h);std::vector<u32> t(s->w*s->h);ToRGBA(s->fmt,s->w,s->h,s->Data(),t.data());
  if(w!=s->w||h!=s->h){std::vector<u32> n(w*h);for(u32 y=0;y<h;y++)for(u32 x=0;x<w;x++)n[y*w+x]=t[(y*s->h/h)*s->w+x*s->w/w];t.swap(n);}
  FromRGBA(f,w,h,t.data(),o->Data());return o;}
// HD replacements: Data\HD\tex\<hash of the decoded picture>.dds (DXT5 with mips), used instead of the original while HD is on
#include <map>
typedef uint64_t u64;
namespace eng{extern bool hd;}
namespace lit{void Tag(ID3D11ShaderResourceView*a,ID3D11ShaderResourceView*b,const u32*t,u32 w,u32 h);}
static std::map<u64,ID3D11ShaderResourceView*> hdTex;static bool hdScan=false,dump=false;
static u64 Hash(const u32*p,u32 n){u64 h=1469598103934665603ull;for(u32 i=0;i<n;i++)h=(h^p[i])*1099511628211ull;return h;}
static ID3D11ShaderResourceView*LoadDds(u64 h){char n[64];sprintf(n,"Data\\HD\\tex\\%016llx.dds",h);FILE*f=fopen(n,"rb");if(!f)return nullptr;u32 d[32];ID3D11ShaderResourceView*v=nullptr;
  if(fread(d,4,32,f)==32&&d[0]==0x20534444&&d[21]==MAKEFOURCC('D','X','T','5')){u32 W=d[4],H=d[3],m=std::max(1u,d[7]);std::vector<std::vector<u8>> b(m);std::vector<D3D11_SUBRESOURCE_DATA> q(m);bool k=W&&H&&W<=4096&&H<=4096&&m<=13;
    for(u32 i=0;k&&i<m;i++){u32 w=std::max(1u,W>>i),l=std::max(1u,H>>i),r=(w+3)/4*16;b[i].resize(r*((l+3)/4));k=fread(b[i].data(),1,b[i].size(),f)==b[i].size();q[i]={b[i].data(),r,0};}
    D3D11_TEXTURE2D_DESC t={};t.Width=W;t.Height=H;t.MipLevels=m;t.ArraySize=1;t.Format=DXGI_FORMAT_BC3_UNORM;t.SampleDesc.Count=1;t.Usage=D3D11_USAGE_IMMUTABLE;t.BindFlags=D3D11_BIND_SHADER_RESOURCE;Com<ID3D11Texture2D> x;
    if(k&&SUCCEEDED(gpu::dev->CreateTexture2D(&t,q.data(),x.put())))gpu::dev->CreateShaderResourceView(x,nullptr,&v);else Log("HD texture %016llx failed",h);}
  fclose(f);return v;}
static void Swap(Img&m,const u32*t){m.hdv={};if(m.w<64||m.h<64||m.tries>4)return;m.tries++;
  if(!hdScan){hdScan=true;dump=DEVBUILD&&getenv("AFTERIMAGE_DUMP");WIN32_FIND_DATAA fd;HANDLE h=FindFirstFileA("Data\\HD\\tex\\*.dds",&fd);if(h!=INVALID_HANDLE_VALUE){do hdTex[strtoull(fd.cFileName,nullptr,16)]=nullptr;while(FindNextFileA(h,&fd));FindClose(h);}Log("HD textures: %u",(u32)hdTex.size());}
  u64 h=Hash(t,m.w*m.h);if(dump){char n[64];sprintf(n,"texdump\\%016llx_%ux%u_%d.raw",h,m.w,m.h,(int)m.fmt);if(FILE*f=fopen(n,"rb"))fclose(f);else if((f=fopen(n,"wb"))){fwrite(t,4,m.w*m.h,f);fclose(f);}}
  auto i=hdTex.find(h);if(i==hdTex.end())return;if(!i->second)i->second=LoadDds(h);if(i->second){m.hdv={};i->second->AddRef();*m.hdv.put()=i->second;}}
ID3D11ShaderResourceView* Img::Srv(){
  if(srv&&!dirty)return hdv&&eng::hd?hdv.p:srv.p;
  std::vector<u32> t(w*h);ToRGBA(fmt,w,h,Data(),t.data());
  if(!srv){D3D11_TEXTURE2D_DESC d={};d.Width=w;d.Height=h;d.ArraySize=1;d.Format=DXGI_FORMAT_R8G8B8A8_UNORM;d.SampleDesc.Count=1;d.BindFlags=D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET;d.MiscFlags=D3D11_RESOURCE_MISC_GENERATE_MIPS;
    Com<ID3D11Texture2D> x;HRESULT hr=gpu::dev->CreateTexture2D(&d,nullptr,x.put());if(FAILED(hr)){ONCE("CreateTexture2D %ux%u failed %08lx",w,h,hr);return nullptr;}
    gpu::dev->CreateShaderResourceView(x,nullptr,srv.put());}
  Com<ID3D11Resource> r;srv->GetResource(r.put());gpu::ctx->UpdateSubresource(r,0,nullptr,t.data(),w*4,0);gpu::ctx->GenerateMips(srv);dirty=false;Swap(*this,t.data());lit::Tag(srv,hdv,t.data(),w,h);return hdv&&eng::hd?hdv.p:srv.p;}
