#pragma once
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <d3d11.h>
#include <dxgi.h>
#include <d3dcompiler.h>
// DirectX 7 and 11 headers both define _D3DCOLORVALUE, so rename the older one
#define _D3DCOLORVALUE _D3DCOLORVALUE7
#define D3DCOLORVALUE D3DCOLORVALUE7
#include <ddraw.h>
#include <d3d.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <map>
#include <memory>
#include <string>
#include <vector>
#include <algorithm>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
void Log(const char* f, ...);
#define ONCE(...) do{static bool o=false; if(!o){o=true; Log(__VA_ARGS__);}}while(0)
template<class T> struct Com { T* p=nullptr; Com(){} Com(const Com&o):p(o.p){if(p)p->AddRef();} Com(Com&&o):p(o.p){o.p=nullptr;}
  ~Com(){if(p)p->Release();} Com& operator=(Com o){std::swap(p,o.p);return *this;} T* operator->()const{return p;} operator T*()const{return p;}
  T** put(){if(p)p->Release();p=nullptr;return &p;} };
enum Fmt : u8 { F_X8888, F_A8888, F_4444, F_555, F_565, F_DXT1, F_DXT3, F_DXT5, F_Z };
int  Bpp(Fmt f);                       // bytes per pixel, 0 for block formats
u32  RowBytes(Fmt f, u32 w);           // pitch (per block row for DXT)
u32  ImgBytes(Fmt f, u32 w, u32 h);
void PF(Fmt f, DDPIXELFORMAT& p);
Fmt  FromPF(const DDPIXELFORMAT& p);
void ToRGBA(Fmt f, u32 w, u32 h, const u8* src, u32* dst);   // dst: 0xAABBGGRR
void FromRGBA(Fmt f, u32 w, u32 h, const u32* src, u8* dst);
struct Img {                           // picture content, shared between surfaces after a full copy
  Fmt fmt; u32 w, h; std::vector<u8> buf; Com<ID3D11ShaderResourceView> srv,hdv; int tries=0; bool dirty=true; std::shared_ptr<Img> opaque;
  Img(Fmt f,u32 W,u32 H):fmt(f),w(W),h(H){}
  u8* Data(){ if(buf.empty()) buf.resize(ImgBytes(fmt,w,h)); return buf.data(); }   // allocated on first use
  ID3D11ShaderResourceView* Srv();
};
typedef std::shared_ptr<Img> ImgP;
ImgP Convert(const ImgP& s, Fmt f, u32 w, u32 h);
struct TLV { float x,y,z,rhw; u32 diff,spec; float u0,v0,u1,v1; };
struct Stage { u32 cop=1,ca1=2,ca2=1,aop=1,aa1=2,aa2=1,tci=0,addrU=1,addrV=1,mag=1,min=1; bool tex=false; };
struct PipeState { u32 blend=0,src=2,dst=1,ztest=1,zwrite=1,zfunc=4,atest=0,aref=0,afunc=8,cull=3,spec=0,zbias=0,ckey=0,wire=0; Stage s[3]; ID3D11ShaderResourceView* srv[3]={}; };
namespace gpu {
  extern ID3D11Device* dev; extern ID3D11DeviceContext* ctx; extern u32 W,H; extern CRITICAL_SECTION cs;
  bool Init(); bool SetMode(HWND w,u32 W,u32 H);
  void Clear(DWORD flags,u32 color,float z); void FillRect(const RECT& r,u32 color);
  void Draw(D3D11_PRIMITIVE_TOPOLOGY t,const TLV* v,u32 nv,const u16* idx,u32 ni,const PipeState& s);
  void BlitQuad(ID3D11ShaderResourceView* s,const RECT& dst,float u0,float v0,float u1,float v1,bool key,u32 keyRGB,bool linear);
  void Read(bool front,const RECT& r,u32* bgrx); void Write(const RECT& r,const u32* bgrx);
  void Present(); ID3D11ShaderResourceView* Grab(); void SetViewport(float x,float y,float w,float h,float n,float f);
}
struct Lock_ { Lock_(){EnterCriticalSection(&gpu::cs);} ~Lock_(){LeaveCriticalSection(&gpu::cs);} };
#define LK Lock_ lk_
// The author's test hooks (text files that move the camera or call weather) exist only in builds made with -DAFTERIMAGE_DEV.
#ifdef AFTERIMAGE_DEV
#define DEVBUILD true
#define DEVFILE(n) fopen(n,"r")
#else
#define DEVBUILD false
#define DEVFILE(n) ((FILE*)nullptr)
#endif
