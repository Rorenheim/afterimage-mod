// DirectDraw 7 / Direct3D 7 front end: the subset Black & White uses, on top of gpu.cpp
#include "engine.h"
#include <cstdarg>
#include "options.h"
#define M(r) HRESULT STDMETHODCALLTYPE
#define NI(n) { ONCE("unimplemented: %s", n); return DDERR_UNSUPPORTED; }
void Log(const char* f,...){static FILE* o=fopen("afterimage.log","w");if(!o)return;va_list a;va_start(a,f);vfprintf(o,f,a);va_end(a);fputc('\n',o);fflush(o);}
static HWND g_hwnd;static u32 g_mw,g_mh;
// Full screen: the game stays in its windowed mode, but the window has no border and covers the screen. AFTERIMAGE_WINDOW=1 keeps the ordinary window.
// The game reads its picture size from the registry, so the screen size is put there while it starts and the old values come back afterwards (runblack.exe shares them).
static struct Full{bool on=false,other=false,set=false;DWORD w=0,h=0,o[3]={};
  static bool Key(HKEY&k){return !RegOpenKeyExA(HKEY_CURRENT_USER,"Software\\Lionhead Studios Ltd\\Black & White\\BWSetup",0,KEY_READ|KEY_WRITE,&k);}
  static void Put(HKEY k,const DWORD*v){const char*n[]={"ScreenW","ScreenH","FullScreen"};for(int i=0;i<3;i++)RegSetValueExA(k,n[i],0,REG_DWORD,(const BYTE*)&v[i],4);}
  void Start(){if(getenv("AFTERIMAGE_WINDOW"))return;w=GetSystemMetrics(SM_CXSCREEN);h=GetSystemMetrics(SM_CYSCREEN);opt::Load();if(opt::w&&(opt::w!=w||opt::h!=h)&&opt::Fits(opt::w,opt::h)){w=opt::w;h=opt::h;other=true;}HKEY k;if(!w||!h||!Key(k))return;const char*n[]={"ScreenW","ScreenH","FullScreen"};bool ok=true;
    for(int i=0;i<3;i++){DWORD z=4;ok&=!RegQueryValueExA(k,n[i],nullptr,nullptr,(BYTE*)&o[i],&z);}if(ok){DWORD v[]={w,h,0};Put(k,v);on=true;opt::nowW=w;opt::nowH=h;}RegCloseKey(k);}
  void Restore(){HKEY k;if(on&&o[0]&&Key(k)){Put(k,o);o[0]=0;RegCloseKey(k);}}
  void Cover(HWND x){if(!on||!x)return;if(other&&!set){set=true;DEVMODEA m={};m.dmSize=sizeof m;m.dmPelsWidth=w;m.dmPelsHeight=h;m.dmFields=DM_PELSWIDTH|DM_PELSHEIGHT;LONG r=ChangeDisplaySettingsA(&m,CDS_FULLSCREEN);Log("screen set to %lux%lu: %ld",w,h,r);} // Windows undoes this when the game ends
    LONG s=GetWindowLongA(x,GWL_STYLE),n=(s&~(WS_OVERLAPPEDWINDOW))|WS_POPUP;if(s!=n){SetWindowLongA(x,GWL_STYLE,n);SetWindowLongA(x,GWL_EXSTYLE,GetWindowLongA(x,GWL_EXSTYLE)&~(WS_EX_CLIENTEDGE|WS_EX_WINDOWEDGE|WS_EX_DLGMODALFRAME));}
    SetWindowPos(x,HWND_TOP,0,0,w,h,SWP_FRAMECHANGED|SWP_SHOWWINDOW);Log("full screen %lux%lu",w,h);}
}full;
template<class I> struct Obj:I{ LONG refs=1; virtual ~Obj(){}
  ULONG STDMETHODCALLTYPE AddRef()override{return InterlockedIncrement(&refs);}
  ULONG STDMETHODCALLTYPE Release()override{LONG r=InterlockedDecrement(&refs);if(!r)delete this;return r;} };
#define SELFQI(iid) HRESULT STDMETHODCALLTYPE QueryInterface(REFIID r,void** o)override{ if(r==iid||r==IID_IUnknown){this->AddRef();*o=this;return S_OK;} *o=nullptr; return E_NOINTERFACE; }

struct Clipper:Obj<IDirectDrawClipper>{ HWND w=nullptr; SELFQI(IID_IDirectDrawClipper)
  M()GetClipList(LPRECT,LPRGNDATA,LPDWORD)override NI("GetClipList") M()GetHWnd(HWND*h)override{*h=w;return DD_OK;} M()Initialize(LPDIRECTDRAW,DWORD)override{return DD_OK;}
  M()IsClipListChanged(WINBOOL*b)override{*b=0;return DD_OK;} M()SetClipList(LPRGNDATA,DWORD)override{return DD_OK;} M()SetHWnd(DWORD,HWND h)override{w=h;return DD_OK;} };

enum Kind{K_IMG,K_PRIMARY,K_BACK,K_Z};
static bool HasAlpha(Fmt f){return f==F_A8888||f==F_4444||f==F_DXT1||f==F_DXT3||f==F_DXT5;}
struct Surf:Obj<IDirectDrawSurface7>{
  Kind kind=K_IMG;Fmt fmt=F_X8888;u32 w=0,h=0;DDSCAPS2 caps={};ImgP img;Surf*back=nullptr;Surf*zb=nullptr;IDirectDraw7*dd=nullptr;IDirectDrawClipper*clip=nullptr;
  bool hasKey=false;u32 key=0;HDC dc=nullptr;HBITMAP bmp=nullptr;u32*bits=nullptr;DWORD lockFlags=0;std::vector<u32> tmp;
  ~Surf(){LK;if(back)back->Release();if(zb)zb->Release();if(clip)clip->Release();if(dc){DeleteDC(dc);DeleteObject(bmp);}}
  SELFQI(IID_IDirectDrawSurface7)
  Img* Own(){ // private, writable content in this surface's own format
    if(!img)img=std::make_shared<Img>(fmt,w,h);
    else if(img->fmt!=fmt||img->w!=w||img->h!=h)img=Convert(img,fmt,w,h);
    else if(img.use_count()>1){auto n=std::make_shared<Img>(fmt,w,h);if(!img->buf.empty())n->buf=img->buf;img=n;}
    img->opaque.reset();img->dirty=true;return img.get(); }
  ID3D11ShaderResourceView* Srv(){if(kind!=K_IMG)return nullptr;if(!img)img=std::make_shared<Img>(fmt,w,h);return img->Srv();}
  u32 KeyRGB(){u32 c;u32 k=key;ToRGBA(Bpp(fmt)?fmt:F_X8888,1,1,(u8*)&k,&c);return(c&0xff00)|((c&255)<<16)|((c>>16)&255);}
  void Desc(DDSURFACEDESC2*d){memset(d,0,sizeof*d);d->dwSize=sizeof*d;d->dwFlags=DDSD_CAPS|DDSD_WIDTH|DDSD_HEIGHT|DDSD_PIXELFORMAT;d->dwWidth=w;d->dwHeight=h;d->ddsCaps=caps;PF(fmt,d->ddpfPixelFormat);
    if(Bpp(fmt)){d->dwFlags|=DDSD_PITCH;d->lPitch=RowBytes(fmt,w);}else{d->dwFlags|=DDSD_LINEARSIZE;d->dwLinearSize=ImgBytes(fmt,w,h);}}
  RECT Full(){return RECT{0,0,(LONG)w,(LONG)h};}
  // any surface <-> 0xAABBGGRR pixels
  void Get(const RECT&r,std::vector<u32>&o){int rw=r.right-r.left,rh=r.bottom-r.top;o.assign(rw*rh,0);
    if(kind==K_IMG){if(!img)return;Img*i=img.get();std::vector<u32>t(i->w*i->h);ToRGBA(i->fmt,i->w,i->h,i->Data(),t.data());for(int y=0;y<rh;y++)for(int x=0;x<rw;x++){int sx=(r.left+x)*(int)i->w/(int)w,sy=(r.top+y)*(int)i->h/(int)h;if(sx>=0&&sy>=0&&sx<(int)i->w&&sy<(int)i->h)o[y*rw+x]=t[sy*i->w+sx];}}
    else if(kind!=K_Z){gpu::Read(kind==K_PRIMARY,r,o.data());for(auto&v:o)v=0xff000000|(v&0xff00)|((v&255)<<16)|((v>>16)&255);}}
  M()AddAttachedSurface(LPDIRECTDRAWSURFACE7 s)override{Surf*z=(Surf*)s;z->AddRef();if(zb)zb->Release();zb=z;return DD_OK;}
  M()DeleteAttachedSurface(DWORD,LPDIRECTDRAWSURFACE7)override{if(zb){zb->Release();zb=nullptr;}return DD_OK;}
  M()GetAttachedSurface(LPDDSCAPS2 c,LPDIRECTDRAWSURFACE7*o)override{Surf*s=(c->dwCaps&DDSCAPS_ZBUFFER)?zb:(c->dwCaps&(DDSCAPS_BACKBUFFER|DDSCAPS_FLIP|DDSCAPS_3DDEVICE))?back:nullptr;*o=s;if(!s)return DDERR_NOTFOUND;s->AddRef();return DD_OK;}
  M()Flip(LPDIRECTDRAWSURFACE7,DWORD)override{LK;gpu::Present();return DD_OK;}
  M()Blt(LPRECT dr,LPDIRECTDRAWSURFACE7 ss,LPRECT sr,DWORD fl,LPDDBLTFX fx)override{ LK; Surf*s=(Surf*)ss; RECT D=dr?*dr:Full();
    if(kind==K_Z){if(fl&DDBLT_DEPTHFILL)gpu::Clear(D3DCLEAR_ZBUFFER,0,1);return DD_OK;}
    if(kind==K_PRIMARY&&s&&s->kind==K_BACK){gpu::Present();return DD_OK;}
    if(fl&DDBLT_COLORFILL){u32 c=fx->dwFillColor;if(kind==K_IMG){if(!Bpp(fmt))return DD_OK;Img*i=Own();u8*p=i->Data();u32 pt=RowBytes(fmt,w);int b=Bpp(fmt);
        for(int y=std::max(0L,D.top);y<std::min<int>(h,D.bottom);y++)for(int x=std::max(0L,D.left);x<std::min<int>(w,D.right);x++)memcpy(p+y*pt+x*b,&c,b);}
      else gpu::FillRect(D,c);return DD_OK;}
    if(!s)return DDERR_UNSUPPORTED; RECT S=sr?*sr:s->Full(); bool k=(fl&(DDBLT_KEYSRC|DDBLT_KEYSRCOVERRIDE))&&s->hasKey;
    int dw=D.right-D.left,dh=D.bottom-D.top,sw=S.right-S.left,sh=S.bottom-S.top;if(dw<=0||dh<=0||sw<=0||sh<=0)return DD_OK;
    if(kind!=K_IMG){ if(kind==K_PRIMARY){ONCE("picture drawn straight to the screen");POINT p={0,0};if(g_hwnd)ClientToScreen(g_hwnd,&p);if(clip)OffsetRect(&D,-p.x,-p.y);}
      if(s->kind==K_IMG){gpu::BlitQuad(s->Srv(),D,(float)S.left/s->w,(float)S.top/s->h,(float)S.right/s->w,(float)S.bottom/s->h,k,k?s->KeyRGB():0,!k&&(sw!=dw||sh!=dh));}
      else{std::vector<u32>t;s->Get(S,t);Img i(F_A8888,sw,sh);FromRGBA(F_A8888,sw,sh,t.data(),i.Data());gpu::BlitQuad(i.Srv(),D,0,0,1,1,false,0,false);}
      if(kind==K_PRIMARY)gpu::Present();return DD_OK; }
    if(s->kind==K_IMG&&!k&&!D.left&&!D.top&&dw==(int)w&&dh==(int)h&&!S.left&&!S.top&&sw==(int)s->w&&sh==(int)s->h){ // full copy: keep the original quality
      if(!s->img){img.reset();return DD_OK;} img=s->img;
      if(!HasAlpha(fmt)&&HasAlpha(img->fmt)){if(!img->opaque)img->opaque=Convert(img,F_X8888,img->w,img->h);ImgP q=img->opaque;img=q;}
      return DD_OK; }
    std::vector<u32> a,b;s->Get(S,a);Get(Full(),b);u32 kr=k?s->KeyRGB():0;kr=(kr&0xff00)|((kr&255)<<16)|((kr>>16)&255);
    for(int y=0;y<dh;y++)for(int x=0;x<dw;x++){int X=D.left+x,Y=D.top+y;if(X<0||Y<0||X>=(int)w||Y>=(int)h)continue;u32 v=a[(y*sh/dh)*sw+x*sw/dw];if(k&&(v&0xffffff)==kr)continue;b[Y*w+X]=v;}
    Img*i=Own();FromRGBA(fmt,w,h,b.data(),i->Data());return DD_OK; }
  M()BltFast(DWORD x,DWORD y,LPDIRECTDRAWSURFACE7 s,LPRECT r,DWORD t)override{RECT S=r?*r:((Surf*)s)->Full();RECT D={(LONG)x,(LONG)y,(LONG)x+S.right-S.left,(LONG)y+S.bottom-S.top};return Blt(&D,s,&S,(t&DDBLTFAST_SRCCOLORKEY)?DDBLT_KEYSRC:0,nullptr);}
  M()Lock(LPRECT r,LPDDSURFACEDESC2 d,DWORD fl,HANDLE)override{LK;Desc(d);lockFlags=fl;u8*p;
    if(kind==K_IMG)p=(fl&DDLOCK_READONLY)&&img&&img->fmt==fmt&&img->w==w&&img->h==h?img->Data():Own()->Data();
    else{tmp.resize(w*h);if(kind!=K_Z&&!(fl&DDLOCK_WRITEONLY))gpu::Read(kind==K_PRIMARY,Full(),tmp.data());p=(u8*)tmp.data();}
    if(r)p+=Bpp(fmt)?r->top*RowBytes(fmt,w)+r->left*Bpp(fmt):(r->top/4)*RowBytes(fmt,w)+(r->left/4)*(fmt==F_DXT1?8:16);
    d->dwFlags|=DDSD_LPSURFACE;d->lpSurface=p;return DD_OK;}
  M()Unlock(LPRECT)override{LK;if(kind==K_BACK&&!(lockFlags&DDLOCK_READONLY)&&!tmp.empty())gpu::Write(Full(),tmp.data());tmp.clear();if(img&&!(lockFlags&DDLOCK_READONLY))img->dirty=true;return DD_OK;}
  M()GetDC(HDC*o)override{LK;if(!dc){BITMAPINFO b={};b.bmiHeader.biSize=sizeof b.bmiHeader;b.bmiHeader.biWidth=w;b.bmiHeader.biHeight=-(LONG)h;b.bmiHeader.biPlanes=1;b.bmiHeader.biBitCount=32;dc=CreateCompatibleDC(nullptr);bmp=CreateDIBSection(dc,&b,DIB_RGB_COLORS,(void**)&bits,nullptr,0);SelectObject(dc,bmp);}
    std::vector<u32>t;Get(Full(),t);FromRGBA(F_A8888,w,h,t.data(),(u8*)bits);*o=dc;return DD_OK;}
  M()ReleaseDC(HDC)override{LK;GdiFlush();if(kind==K_IMG){std::vector<u32>t(w*h);ToRGBA(HasAlpha(fmt)?F_A8888:F_X8888,w,h,(u8*)bits,t.data());FromRGBA(fmt,w,h,t.data(),Own()->Data());}else if(kind==K_BACK)gpu::Write(Full(),bits);return DD_OK;}
  M()GetSurfaceDesc(LPDDSURFACEDESC2 d)override{Desc(d);return DD_OK;} M()GetPixelFormat(LPDDPIXELFORMAT p)override{PF(fmt,*p);return DD_OK;} M()GetCaps(LPDDSCAPS2 c)override{*c=caps;return DD_OK;}
  M()SetColorKey(DWORD,LPDDCOLORKEY k)override{hasKey=k!=nullptr;if(k)key=k->dwColorSpaceLowValue;return DD_OK;} M()GetColorKey(DWORD,LPDDCOLORKEY k)override{if(!hasKey)return DDERR_NOCOLORKEY;k->dwColorSpaceLowValue=k->dwColorSpaceHighValue=key;return DD_OK;}
  M()SetClipper(LPDIRECTDRAWCLIPPER c)override{if(c)c->AddRef();if(clip)clip->Release();clip=c;return DD_OK;} M()GetClipper(LPDIRECTDRAWCLIPPER*c)override{*c=clip;if(!clip)return DDERR_NOCLIPPERATTACHED;clip->AddRef();return DD_OK;}
  M()IsLost()override{return DD_OK;} M()Restore()override{return DD_OK;} M()GetBltStatus(DWORD)override{return DD_OK;} M()GetFlipStatus(DWORD)override{return DD_OK;}
  M()GetDDInterface(LPVOID*o)override{*o=dd;dd->AddRef();return DD_OK;}
  M()AddOverlayDirtyRect(LPRECT)override NI("AddOverlayDirtyRect") M()BltBatch(LPDDBLTBATCH,DWORD,DWORD)override NI("BltBatch")
  M()EnumAttachedSurfaces(LPVOID,LPDDENUMSURFACESCALLBACK7)override{return DD_OK;} M()EnumOverlayZOrders(DWORD,LPVOID,LPDDENUMSURFACESCALLBACK7)override NI("EnumOverlayZOrders")
  M()GetOverlayPosition(LPLONG,LPLONG)override NI("GetOverlayPosition") M()GetPalette(LPDIRECTDRAWPALETTE*)override{return DDERR_NOPALETTEATTACHED;} M()Initialize(LPDIRECTDRAW,LPDDSURFACEDESC2)override{return DDERR_ALREADYINITIALIZED;}
  M()SetOverlayPosition(LONG,LONG)override NI("SetOverlayPosition") M()SetPalette(LPDIRECTDRAWPALETTE)override NI("SetPalette") M()UpdateOverlay(LPRECT,LPDIRECTDRAWSURFACE7,LPRECT,DWORD,LPDDOVERLAYFX)override NI("UpdateOverlay")
  M()UpdateOverlayDisplay(DWORD)override NI("UpdateOverlayDisplay") M()UpdateOverlayZOrder(DWORD,LPDIRECTDRAWSURFACE7)override NI("UpdateOverlayZOrder") M()PageLock(DWORD)override{return DD_OK;} M()PageUnlock(DWORD)override{return DD_OK;}
  M()SetSurfaceDesc(LPDDSURFACEDESC2,DWORD)override NI("SetSurfaceDesc") M()SetPrivateData(REFGUID,LPVOID,DWORD,DWORD)override NI("SetPrivateData") M()GetPrivateData(REFGUID,LPVOID,LPDWORD)override{return DDERR_NOTFOUND;} M()FreePrivateData(REFGUID)override{return DD_OK;}
  M()GetUniquenessValue(LPDWORD v)override{*v=0;return DD_OK;} M()ChangeUniquenessValue()override{return DD_OK;} M()SetPriority(DWORD)override{return DD_OK;} M()GetPriority(LPDWORD p)override{*p=0;return DD_OK;} M()SetLOD(DWORD)override{return DD_OK;} M()GetLOD(LPDWORD p)override{*p=0;return DD_OK;}
};

struct VBuf:Obj<IDirect3DVertexBuffer7>{ D3DVERTEXBUFFERDESC d;std::vector<u8> mem; SELFQI(IID_IDirect3DVertexBuffer7)
  M()Lock(DWORD,void**p,DWORD*n)override{*p=mem.data();if(n)*n=mem.size();return D3D_OK;} M()Unlock()override{return D3D_OK;} M()GetVertexBufferDesc(D3DVERTEXBUFFERDESC*o)override{*o=d;return D3D_OK;} M()Optimize(IDirect3DDevice7*,DWORD)override{return D3D_OK;}
  M()ProcessVertices(DWORD,DWORD,DWORD,IDirect3DVertexBuffer7*,DWORD,IDirect3DDevice7*,DWORD)override NI("ProcessVertices") M()ProcessVerticesStrided(DWORD,DWORD,DWORD,D3DDRAWPRIMITIVESTRIDEDDATA*,DWORD,IDirect3DDevice7*,DWORD)override NI("ProcessVerticesStrided") };
static u32 FvfSize(DWORD f){u32 n=(f&0xe)==D3DFVF_XYZRHW?16:12;if(f&D3DFVF_NORMAL)n+=12;if(f&D3DFVF_RESERVED1)n+=4;if(f&D3DFVF_DIFFUSE)n+=4;if(f&D3DFVF_SPECULAR)n+=4;return n+8*((f>>8)&15);}

struct Dev:Obj<IDirect3DDevice7>{
  IDirect3D7*d3d=nullptr;Surf*rt=nullptr;DWORD rs[256]={},ts[8][32]={};Surf*tex[8]={};D3DVIEWPORT7 vp={};D3DMATRIX mat[32]={};D3DMATERIAL7 mtl={};
  struct Op{u8 k,st;u32 s,v;};typedef std::vector<Op> Block;std::vector<Block> blocks{Block()};Block*rec=nullptr;Block cur;std::vector<TLV> vtx;std::vector<u16> ix;
  Dev(){rs[D3DRENDERSTATE_ZENABLE]=1;rs[D3DRENDERSTATE_ZWRITEENABLE]=1;rs[D3DRENDERSTATE_SRCBLEND]=2;rs[D3DRENDERSTATE_DESTBLEND]=1;rs[D3DRENDERSTATE_CULLMODE]=3;rs[D3DRENDERSTATE_ZFUNC]=4;rs[D3DRENDERSTATE_ALPHAFUNC]=8;rs[D3DRENDERSTATE_FILLMODE]=3;rs[D3DRENDERSTATE_SHADEMODE]=2;
    for(int i=0;i<8;i++){DWORD*t=ts[i];t[1]=i?1:4;t[2]=2;t[3]=1;t[4]=i?1:2;t[5]=2;t[6]=1;t[11]=i;t[12]=t[13]=t[14]=1;t[16]=t[17]=1;t[18]=1;}}
  ~Dev(){for(auto t:tex)if(t)t->Release();}
  SELFQI(IID_IDirect3DDevice7)
  M()GetCaps(D3DDEVICEDESC7*d)override{memset(d,0,sizeof*d);d->dwDevCaps=D3DDEVCAPS_FLOATTLVERTEX|D3DDEVCAPS_EXECUTESYSTEMMEMORY|D3DDEVCAPS_TLVERTEXSYSTEMMEMORY|D3DDEVCAPS_TLVERTEXVIDEOMEMORY|D3DDEVCAPS_TEXTUREVIDEOMEMORY|D3DDEVCAPS_DRAWPRIMTLVERTEX|D3DDEVCAPS_DRAWPRIMITIVES2|D3DDEVCAPS_DRAWPRIMITIVES2EX|D3DDEVCAPS_HWRASTERIZATION;
    D3DPRIMCAPS&c=d->dpcTriCaps;c.dwSize=sizeof c;c.dwMiscCaps=0x72;c.dwRasterCaps=D3DPRASTERCAPS_ZTEST|D3DPRASTERCAPS_ZBIAS|D3DPRASTERCAPS_ANISOTROPY|D3DPRASTERCAPS_MIPMAPLODBIAS|D3DPRASTERCAPS_SUBPIXEL;c.dwZCmpCaps=c.dwAlphaCmpCaps=0xff;c.dwSrcBlendCaps=c.dwDestBlendCaps=0x1fff;c.dwShadeCaps=0xfffff;c.dwTextureCaps=D3DPTEXTURECAPS_PERSPECTIVE|D3DPTEXTURECAPS_ALPHA|D3DPTEXTURECAPS_TRANSPARENCY;c.dwTextureFilterCaps=0x3003f3f;c.dwTextureBlendCaps=0xff;c.dwTextureAddressCaps=0x1f;d->dpcLineCaps=c;
    d->dwDeviceRenderBitDepth=DDBD_16|DDBD_32;d->dwDeviceZBufferBitDepth=DDBD_16|DDBD_24|DDBD_32;d->dwMinTextureWidth=d->dwMinTextureHeight=1;d->dwMaxTextureWidth=d->dwMaxTextureHeight=2048;d->dwMaxTextureRepeat=8192;d->dwMaxTextureAspectRatio=2048;d->dwMaxAnisotropy=16;d->dvGuardBandLeft=d->dvGuardBandTop=-32768;d->dvGuardBandRight=d->dvGuardBandBottom=32768;
    d->dwFVFCaps=8;d->dwTextureOpCaps=0xffff;d->wMaxTextureBlendStages=3;d->wMaxSimultaneousTextures=3;d->dwMaxActiveLights=8;d->dvMaxVertexW=1e10f;d->deviceGUID=IID_IDirect3DHALDevice;return D3D_OK;}
  M()EnumTextureFormats(LPD3DENUMPIXELFORMATSCALLBACK cb,void*c)override{for(Fmt f:{F_555,F_565,F_4444,F_X8888,F_A8888,F_DXT1,F_DXT3}){DDPIXELFORMAT p;PF(f,p);if(cb(&p,c)!=D3DENUMRET_OK)break;}return D3D_OK;}
  M()BeginScene()override{return D3D_OK;} M()EndScene()override{return D3D_OK;} M()GetDirect3D(IDirect3D7**o)override{*o=d3d;d3d->AddRef();return D3D_OK;}
  M()SetRenderTarget(IDirectDrawSurface7*s,DWORD)override{rt=(Surf*)s;if(rt->kind!=K_BACK)ONCE("render target is not the back buffer");return D3D_OK;} M()GetRenderTarget(IDirectDrawSurface7**o)override{*o=rt;rt->AddRef();return D3D_OK;}
  M()Clear(DWORD n,D3DRECT*r,DWORD f,D3DCOLOR c,D3DVALUE z,DWORD)override{LK;if(n&&r&&(f&D3DCLEAR_TARGET)&&!(r->x1<=0&&r->y1<=0&&r->x2>=(LONG)gpu::W&&r->y2>=(LONG)gpu::H)){for(DWORD i=0;i<n;i++)gpu::FillRect(*(RECT*)&r[i],c);f&=~D3DCLEAR_TARGET;}gpu::Clear(f,c,z);return D3D_OK;}
  M()SetTransform(D3DTRANSFORMSTATETYPE s,D3DMATRIX*m)override{if(s<32)mat[s]=*m;return D3D_OK;} M()GetTransform(D3DTRANSFORMSTATETYPE s,D3DMATRIX*m)override{if(s<32)*m=mat[s];return D3D_OK;}
  M()SetViewport(D3DVIEWPORT7*v)override{LK;vp=*v;gpu::SetViewport(v->dwX,v->dwY,v->dwWidth,v->dwHeight,0,1);return D3D_OK;} M()GetViewport(D3DVIEWPORT7*v)override{*v=vp;return D3D_OK;}
  M()MultiplyTransform(D3DTRANSFORMSTATETYPE,D3DMATRIX*)override NI("MultiplyTransform") M()SetMaterial(D3DMATERIAL7*m)override{mtl=*m;return D3D_OK;} M()GetMaterial(D3DMATERIAL7*m)override{*m=mtl;return D3D_OK;} M()SetLight(DWORD,D3DLIGHT7*)override{return D3D_OK;} M()GetLight(DWORD,D3DLIGHT7*)override NI("GetLight")
  void Apply(const Op&o){if(o.k==0){if(o.s<256)rs[o.s]=o.v;}else if(o.k==1){if(o.st<8&&o.s<32){ts[o.st][o.s]=o.v;if(o.s==12)ts[o.st][13]=ts[o.st][14]=o.v;}}else if(o.st<8){Surf*s=(Surf*)(uintptr_t)o.v;if(s)s->AddRef();if(tex[o.st])tex[o.st]->Release();tex[o.st]=s;}}
  void Do(const Op&o){LK;if(rec)rec->push_back(o);else Apply(o);}
  M()SetRenderState(D3DRENDERSTATETYPE s,DWORD v)override{Do({0,0,(u32)s,v});return D3D_OK;} M()GetRenderState(D3DRENDERSTATETYPE s,LPDWORD v)override{*v=(u32)s<256?rs[s]:0;return D3D_OK;}
  M()SetTexture(DWORD i,IDirectDrawSurface7*s)override{Do({2,(u8)i,0,(u32)(uintptr_t)s});return D3D_OK;} M()GetTexture(DWORD i,IDirectDrawSurface7**o)override{*o=i<8?tex[i]:nullptr;if(*o)(*o)->AddRef();return D3D_OK;}
  M()SetTextureStageState(DWORD i,D3DTEXTURESTAGESTATETYPE s,DWORD v)override{Do({1,(u8)i,(u32)s,v});return D3D_OK;} M()GetTextureStageState(DWORD i,D3DTEXTURESTAGESTATETYPE s,LPDWORD v)override{*v=i<8&&(u32)s<32?ts[i][s]:0;return D3D_OK;}
  M()BeginStateBlock()override{LK;cur.clear();rec=&cur;return D3D_OK;} M()EndStateBlock(LPDWORD h)override{LK;if(!rec)return D3DERR_NOTINBEGINSTATEBLOCK;rec=nullptr;blocks.push_back(cur);*h=blocks.size()-1;return D3D_OK;}
  M()ApplyStateBlock(DWORD h)override{LK;if(!h||h>=blocks.size())return D3DERR_INVALIDSTATEBLOCK;for(auto&o:blocks[h])if(rec)rec->push_back(o);else Apply(o);return D3D_OK;} M()DeleteStateBlock(DWORD h)override{LK;if(h&&h<blocks.size())blocks[h].clear();return D3D_OK;}
  M()CaptureStateBlock(DWORD)override NI("CaptureStateBlock") M()CreateStateBlock(D3DSTATEBLOCKTYPE,LPDWORD)override NI("CreateStateBlock") M()ValidateDevice(LPDWORD p)override{*p=1;return D3D_OK;}
  void Draw(u32 t,DWORD f,const void*data,u32 nv,const u16*idx,u32 ni){ LK; if(!nv)return; if((f&0xe)!=D3DFVF_XYZRHW){ONCE("untransformed vertices, format %lx, not drawn",f);return;}
    const u8*p=(const u8*)data;u32 sz=FvfSize(f),nt=(f>>8)&15;vtx.resize(nv);
    for(u32 i=0;i<nv;i++,p+=sz){TLV&v=vtx[i];const u8*q=p;memcpy(&v,q,16);q+=16;if(f&D3DFVF_RESERVED1)q+=4;v.diff=~0u;v.spec=0;if(f&D3DFVF_DIFFUSE){memcpy(&v.diff,q,4);q+=4;}if(f&D3DFVF_SPECULAR){memcpy(&v.spec,q,4);q+=4;}v.u0=v.v0=v.u1=v.v1=0;if(nt)memcpy(&v.u0,q,8);if(nt>1)memcpy(&v.u1,q+8,8);}
    D3D11_PRIMITIVE_TOPOLOGY top;switch(t){case 1:top=D3D11_PRIMITIVE_TOPOLOGY_POINTLIST;break;case 2:top=D3D11_PRIMITIVE_TOPOLOGY_LINELIST;break;case 3:top=D3D11_PRIMITIVE_TOPOLOGY_LINESTRIP;break;case 5:top=D3D11_PRIMITIVE_TOPOLOGY_TRIANGLESTRIP;break;default:top=D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST;}
    if(t==6){u32 n=idx?ni:nv;ix.clear();for(u32 i=2;i<n;i++){u16 a=0,b=i-1,c=i;if(idx){a=idx[0];b=idx[i-1];c=idx[i];}ix.push_back(a);ix.push_back(b);ix.push_back(c);}idx=ix.data();ni=ix.size();if(!ni)return;}
    PipeState s;s.blend=rs[D3DRENDERSTATE_ALPHABLENDENABLE];s.src=rs[D3DRENDERSTATE_SRCBLEND];s.dst=rs[D3DRENDERSTATE_DESTBLEND];s.ztest=rs[D3DRENDERSTATE_ZENABLE];s.zwrite=rs[D3DRENDERSTATE_ZWRITEENABLE];s.zfunc=rs[D3DRENDERSTATE_ZFUNC];s.atest=rs[D3DRENDERSTATE_ALPHATESTENABLE];s.aref=rs[D3DRENDERSTATE_ALPHAREF];s.afunc=rs[D3DRENDERSTATE_ALPHAFUNC];s.cull=rs[D3DRENDERSTATE_CULLMODE];s.spec=rs[D3DRENDERSTATE_SPECULARENABLE];s.zbias=rs[D3DRENDERSTATE_ZBIAS];s.wire=rs[D3DRENDERSTATE_FILLMODE]==2;
    for(int i=0;i<3;i++){DWORD*q=ts[i];Stage&g=s.s[i];g.cop=q[1];g.ca1=q[2];g.ca2=q[3];g.aop=q[4];g.aa1=q[5];g.aa2=q[6];g.tci=q[11];g.addrU=q[13];g.addrV=q[14];g.mag=q[16];g.min=q[17];if(g.cop<=1)break;s.srv[i]=tex[i]?tex[i]->Srv():nullptr;}
    gpu::Draw(top,vtx.data(),nv,idx,ni,s); }
  M()DrawPrimitive(D3DPRIMITIVETYPE t,DWORD f,void*v,DWORD n,DWORD)override{Draw(t,f,v,n,nullptr,0);return D3D_OK;}
  M()DrawIndexedPrimitive(D3DPRIMITIVETYPE t,DWORD f,void*v,DWORD n,WORD*i,DWORD ni,DWORD)override{Draw(t,f,v,n,i,ni);return D3D_OK;}
  M()DrawPrimitiveVB(D3DPRIMITIVETYPE t,IDirect3DVertexBuffer7*b,DWORD s,DWORD n,DWORD)override{VBuf*v=(VBuf*)b;Draw(t,v->d.dwFVF,v->mem.data()+s*FvfSize(v->d.dwFVF),n,nullptr,0);return D3D_OK;}
  M()DrawIndexedPrimitiveVB(D3DPRIMITIVETYPE t,IDirect3DVertexBuffer7*b,DWORD s,DWORD n,WORD*i,DWORD ni,DWORD)override{VBuf*v=(VBuf*)b;Draw(t,v->d.dwFVF,v->mem.data()+s*FvfSize(v->d.dwFVF),n,i,ni);return D3D_OK;}
  M()DrawPrimitiveStrided(D3DPRIMITIVETYPE,DWORD,D3DDRAWPRIMITIVESTRIDEDDATA*,DWORD,DWORD)override NI("DrawPrimitiveStrided") M()DrawIndexedPrimitiveStrided(D3DPRIMITIVETYPE,DWORD,D3DDRAWPRIMITIVESTRIDEDDATA*,DWORD,WORD*,DWORD,DWORD)override NI("DrawIndexedPrimitiveStrided")
  M()SetClipStatus(D3DCLIPSTATUS*)override{return D3D_OK;} M()GetClipStatus(D3DCLIPSTATUS*)override NI("GetClipStatus") M()ComputeSphereVisibility(D3DVECTOR*,D3DVALUE*,DWORD,DWORD,DWORD*)override NI("ComputeSphereVisibility") M()PreLoad(IDirectDrawSurface7*)override{return D3D_OK;}
  M()Load(IDirectDrawSurface7*d,POINT*p,IDirectDrawSurface7*s,RECT*r,DWORD)override{RECT S=r?*r:((Surf*)s)->Full();LONG x=p?p->x:0,y=p?p->y:0;RECT D={x,y,x+S.right-S.left,y+S.bottom-S.top};return d->Blt(&D,s,&S,0,nullptr);}
  M()LightEnable(DWORD,WINBOOL)override{return D3D_OK;} M()GetLightEnable(DWORD,WINBOOL*b)override{*b=0;return D3D_OK;} M()SetClipPlane(DWORD,D3DVALUE*)override{return D3D_OK;} M()GetClipPlane(DWORD,D3DVALUE*)override NI("GetClipPlane") M()GetInfo(DWORD,void*,DWORD)override{return S_FALSE;}
};

struct D3D:Obj<IDirect3D7>{ IDirectDraw7*dd;D3D(IDirectDraw7*d):dd(d){} HRESULT STDMETHODCALLTYPE QueryInterface(REFIID r,void**o)override{if(r==IID_IDirect3D7){AddRef();*o=this;return S_OK;}return dd->QueryInterface(r,o);}
  M()EnumDevices(LPD3DENUMDEVICESCALLBACK7 cb,void*c)override{Dev d;D3DDEVICEDESC7 x;d.GetCaps(&x);cb((char*)"Afterimage",(char*)"Direct3D HAL",&x,c);return D3D_OK;}
  M()CreateDevice(REFCLSID,IDirectDrawSurface7*s,IDirect3DDevice7**o)override{LK;Dev*d=new Dev;d->d3d=this;d->rt=(Surf*)s;*o=d;Log("device created");return D3D_OK;}
  M()CreateVertexBuffer(D3DVERTEXBUFFERDESC*d,IDirect3DVertexBuffer7**o,DWORD)override{VBuf*v=new VBuf;v->d=*d;v->mem.resize(FvfSize(d->dwFVF)*d->dwNumVertices);*o=v;return D3D_OK;}
  M()EnumZBufferFormats(REFCLSID,LPD3DENUMPIXELFORMATSCALLBACK cb,void*c)override{for(u32 b:{16,24,32}){DDPIXELFORMAT p;PF(F_Z,p);p.dwZBufferBitDepth=b;p.dwZBitMask=b==32?~0u:(1u<<b)-1;if(cb(&p,c)!=D3DENUMRET_OK)break;}return D3D_OK;}
  M()EvictManagedTextures()override{return D3D_OK;} };

struct DD:Obj<IDirectDraw7>{
  HRESULT STDMETHODCALLTYPE QueryInterface(REFIID r,void**o)override{if(r==IID_IDirect3D7){*o=new D3D(this);return S_OK;}if(r==IID_IDirectDraw7||r==IID_IDirectDraw4||r==IID_IDirectDraw2||r==IID_IDirectDraw||r==IID_IUnknown){AddRef();*o=this;return S_OK;}*o=nullptr;return E_NOINTERFACE;}
  static void Size(u32&w,u32&h){w=g_mw?g_mw:GetSystemMetrics(SM_CXSCREEN);h=g_mh?g_mh:GetSystemMetrics(SM_CYSCREEN);}
  M()CreateSurface(LPDDSURFACEDESC2 d,LPDIRECTDRAWSURFACE7*o,IUnknown*)override{LK;Surf*s=new Surf;s->dd=this;s->caps=d->ddsCaps;DWORD c=d->ddsCaps.dwCaps;Size(s->w,s->h);if(d->dwFlags&DDSD_WIDTH)s->w=d->dwWidth;if(d->dwFlags&DDSD_HEIGHT)s->h=d->dwHeight;if(d->dwFlags&DDSD_PIXELFORMAT)s->fmt=FromPF(d->ddpfPixelFormat);
    if(c&DDSCAPS_PRIMARYSURFACE){s->kind=K_PRIMARY;s->fmt=F_X8888;if(d->dwFlags&DDSD_BACKBUFFERCOUNT){Surf*b=new Surf;b->dd=this;b->kind=K_BACK;b->w=s->w;b->h=s->h;b->caps.dwCaps=DDSCAPS_BACKBUFFER|DDSCAPS_3DDEVICE|DDSCAPS_VIDEOMEMORY;s->back=b;if(!gpu::SetMode(g_hwnd,s->w,s->h)){delete s;return DDERR_GENERIC;}}}
    else if(c&DDSCAPS_ZBUFFER){s->kind=K_Z;s->fmt=F_Z;}
    else if(c&DDSCAPS_3DDEVICE&&!(c&DDSCAPS_TEXTURE)){s->kind=K_BACK;s->fmt=F_X8888;if(!gpu::SetMode(g_hwnd,s->w,s->h)){delete s;return DDERR_GENERIC;}}
    static int n=0;if(n++<40||s->kind!=K_IMG)Log("surface kind %d fmt %d %ux%u caps %lx",s->kind,s->fmt,s->w,s->h,c);*o=s;return DD_OK;}
  M()CreateClipper(DWORD,LPDIRECTDRAWCLIPPER*o,IUnknown*)override{*o=new Clipper;return DD_OK;} M()SetCooperativeLevel(HWND h,DWORD f)override{Log("cooperative level %p %lx",h,f);if(h)g_hwnd=h;full.Restore();full.Cover(h);return DD_OK;}
  M()SetDisplayMode(DWORD w,DWORD h,DWORD b,DWORD,DWORD)override{Log("display mode %lux%lux%lu",w,h,b);g_mw=w;g_mh=h;return DD_OK;} M()RestoreDisplayMode()override{g_mw=g_mh=0;return DD_OK;}
  M()GetCaps(LPDDCAPS a,LPDDCAPS b)override{for(LPDDCAPS c:{a,b})if(c){DWORD n=c->dwSize;memset(c,0,n);c->dwSize=n;c->dwCaps=DDCAPS_3D|DDCAPS_BLT|DDCAPS_BLTSTRETCH|DDCAPS_BLTCOLORFILL|DDCAPS_COLORKEY|DDCAPS_BLTDEPTHFILL|DDCAPS_CANBLTSYSMEM;c->dwCaps2=DDCAPS2_CANRENDERWINDOWED;c->dwCKeyCaps=DDCKEYCAPS_SRCBLT;c->dwVidMemTotal=c->dwVidMemFree=256<<20;c->ddsCaps.dwCaps=DDSCAPS_3DDEVICE|DDSCAPS_TEXTURE|DDSCAPS_ZBUFFER|DDSCAPS_PRIMARYSURFACE|DDSCAPS_VIDEOMEMORY|DDSCAPS_FLIP;}return DD_OK;}
  M()GetAvailableVidMem(LPDDSCAPS2,LPDWORD t,LPDWORD f)override{if(t)*t=256<<20;if(f)*f=256<<20;return DD_OK;}
  M()GetDeviceIdentifier(LPDDDEVICEIDENTIFIER2 d,DWORD)override{memset(d,0,sizeof*d);strcpy(d->szDriver,"afterimage.dll");strcpy(d->szDescription,"Afterimage");d->dwVendorId=0x1002;d->dwDeviceId=0x744c;d->liDriverVersion.QuadPart=1;return DD_OK;}
  void Mode(DDSURFACEDESC2&d,u32 w,u32 h,bool b32){memset(&d,0,sizeof d);d.dwSize=sizeof d;d.dwFlags=DDSD_WIDTH|DDSD_HEIGHT|DDSD_PITCH|DDSD_PIXELFORMAT|DDSD_REFRESHRATE;d.dwWidth=w;d.dwHeight=h;d.dwRefreshRate=60;Fmt f=b32?F_X8888:F_565;d.lPitch=RowBytes(f,w);PF(f,d.ddpfPixelFormat);}
  M()EnumDisplayModes(DWORD,LPDDSURFACEDESC2,LPVOID c,LPDDENUMMODESCALLBACK2 cb)override{static const u32 m[][2]={{640,480},{800,600},{1024,768},{1280,720},{1280,1024},{1600,1200},{1920,1080},{2560,1440},{3840,2160}};DDSURFACEDESC2 d;for(auto&x:m)for(int b=0;b<2;b++){Mode(d,x[0],x[1],b);if(cb(&d,c)!=DDENUMRET_OK)return DD_OK;}return DD_OK;}
  M()GetDisplayMode(LPDDSURFACEDESC2 d)override{u32 w,h;Size(w,h);Mode(*d,w,h,true);return DD_OK;} M()WaitForVerticalBlank(DWORD,HANDLE)override{return DD_OK;}
  M()Compact()override{return DD_OK;} M()CreatePalette(DWORD,LPPALETTEENTRY,LPDIRECTDRAWPALETTE*,IUnknown*)override NI("CreatePalette") M()DuplicateSurface(LPDIRECTDRAWSURFACE7,LPDIRECTDRAWSURFACE7*)override NI("DuplicateSurface") M()EnumSurfaces(DWORD,LPDDSURFACEDESC2,LPVOID,LPDDENUMSURFACESCALLBACK7)override NI("EnumSurfaces")
  M()FlipToGDISurface()override{return DD_OK;} M()GetFourCCCodes(LPDWORD n,LPDWORD c)override{if(c&&*n>=2){c[0]=MAKEFOURCC('D','X','T','1');c[1]=MAKEFOURCC('D','X','T','3');}*n=2;return DD_OK;} M()GetGDISurface(LPDIRECTDRAWSURFACE7*)override NI("GetGDISurface") M()GetMonitorFrequency(LPDWORD f)override{*f=60;return DD_OK;} M()GetScanLine(LPDWORD l)override{*l=0;return DD_OK;}
  M()GetVerticalBlankStatus(WINBOOL*b)override{*b=1;return DD_OK;} M()Initialize(GUID*)override{return DD_OK;} M()GetSurfaceFromDC(HDC,LPDIRECTDRAWSURFACE7*)override NI("GetSurfaceFromDC") M()RestoreAllSurfaces()override{return DD_OK;} M()TestCooperativeLevel()override{return DD_OK;} M()StartModeTest(LPSIZE,DWORD,DWORD)override NI("StartModeTest") M()EvaluateMode(DWORD,DWORD*)override NI("EvaluateMode")
};
extern "C" HRESULT WINAPI DirectDrawCreateEx_(GUID*,void**o,REFIID,IUnknown*){Log("DirectDrawCreateEx");static bool once=false;if(!once){once=true;eng::Init();}*o=new DD;return DD_OK;}
extern "C" HRESULT WINAPI DirectDrawCreate_(GUID*,IDirectDraw**o,IUnknown*){*o=(IDirectDraw*)new DD;return DD_OK;}
extern "C" HRESULT WINAPI DirectDrawEnumerateA_(LPDDENUMCALLBACKA cb,void*c){cb(nullptr,(char*)"Primary Display Driver",(char*)"display",c);return DD_OK;}
// The original shows a Windows menu bar ("Options") in windowed mode, which pushes the picture down. The window class is made without it, and both window size sums leave out its height.
static void NoMenuBar(){struct{DWORD at;BYTE n,was[4],now[4];}static const P[]={{0x7DBA48,4,{0xC8,0x11,0xC3,0},{0,0,0,0}},{0x7DBAD1,1,{0x57},{0x53}},{0x7DCA3F,1,{1},{0}}};
  for(auto&q:P)if(memcmp((void*)q.at,q.was,q.n)){Log("menu bar code not found");return;}
  for(auto&q:P){DWORD o;VirtualProtect((void*)q.at,q.n,PAGE_EXECUTE_READWRITE,&o);memcpy((void*)q.at,q.now,q.n);VirtualProtect((void*)q.at,q.n,o,&o);FlushInstructionCache(GetCurrentProcess(),(void*)q.at,q.n);}Log("menu bar removed");}
BOOL WINAPI DllMain(HINSTANCE,DWORD r,void*){if(r==DLL_PROCESS_ATTACH){InitializeCriticalSection(&gpu::cs);NoMenuBar();full.Start();}return TRUE;}
// undecorated export names, as the game imports them
asm(".section .drectve,\"yn\"\n .ascii \" -export:DirectDrawCreate=DirectDrawCreate_@12 -export:DirectDrawCreateEx=DirectDrawCreateEx_@16 -export:DirectDrawEnumerateA=DirectDrawEnumerateA_@8\"\n .text\n");
