#pragma once
#include "engine.h"
#include <functional>
// One light for the whole world: high-range picture, separate sunlight picture, shadows, and the passes that put them together
namespace lit{
 struct LT{float dir[4],col[4],sky[4],gnd[4],wx[4],wind[4],sun3[4],moon3[4],clip[4][4][4],cas[4],inv[4][4],cam[4],scr[4],misc[4],mode[4],prev[4][4];}; // see light.hlsl
 extern LT T; extern bool on,hand,nosync;                 // on: this frame's world goes to the high-range picture
 enum{OFF,WORLD,AFTER}; extern int phase;     // WORLD: solid things, two pictures; AFTER: transparent things on the finished picture
 void Install(); void Reload(); void Resize(u32 w,u32 h);
 void Begin(); void Resolve(); void Finish(); // sky starts / before the transparent things / before menus and text
 extern float rs; ID3D11DepthStencilView*Dsv(); ID3D11ShaderResourceView*DepthV(); // the world may be drawn smaller than the screen (quality levels)
 void BindCB(); void Targets(); ID3D11ShaderResourceView* Grab();
 void ClearColor(const float*k);
 bool Cast(const float c[3],float r,const std::function<void(ID3D11DeviceContext*)>&f); // draw into every shadow map the sphere touches
 void CastTLV(D3D11_PRIMITIVE_TOPOLOGY t,const TLV*v,u32 nv,const u16*ix,u32 ni,ID3D11ShaderResourceView*tex,bool alpha);
 void LoadMap(const std::string&land); void Toggled();   // the island's sky map; HD switched on or off
 void Blob(const float p[3],float r); // soft shade a big body puts on the ground, also without sun
 void Lamp(const float p[3],float r,const float c[3],float fall=.12f); void Windows(const float*m,const float*q,u32 n,const float*col);
 struct Pic{Com<ID3D11Texture2D> t;Com<ID3D11RenderTargetView> r;Com<ID3D11ShaderResourceView> v;};Pic Mk(u32 w,u32 h,DXGI_FORMAT f,bool mips=false);void Upload();void Pass(ID3D11PixelShader*p,ID3D11RenderTargetView*r,u32 w,u32 h,std::initializer_list<ID3D11ShaderResourceView*> v);
  extern int quality;extern float detail,localRain,localSky;void PrecipReload();void Precip();bool PrecipInstall();void PrecipTest();void QualityNext();bool QualityStep(); // precip.cpp
 void SkyReload();void SkyResize(u32 w,u32 h);void Weather();void SkyDraw(ID3D11RenderTargetView*out,u32 w,u32 h);void SkyTargets();bool SkyOn(); // sky.cpp
 void Tag(ID3D11ShaderResourceView*a,ID3D11ShaderResourceView*b,const u32*t,u32 w,u32 h);int Fx(ID3D11ShaderResourceView*v);ID3D11PixelShader*PsFx();ID3D11BlendState*Cover();void FxLight(int kind,const TLV*v,u32 n); // effect sheets we draw ourselves
 ID3D11PixelShader*PsW(),*PsLeaf();
}
namespace gpu{ extern Com<ID3D11DepthStencilView> dsv; extern Com<ID3D11ShaderResourceView> depthV; ID3D11RenderTargetView*Back(); Com<ID3DBlob> Comp(const char*e,const char*t); extern Com<ID3D11VertexShader> vmod,vskn,vcit,vct4; extern Com<ID3D11InputLayout> ilm,ils,il,ilc,il4; ID3D11PixelShader*PsWorld(); }
namespace eng{ bool CamInv(float I[4][4]); }
