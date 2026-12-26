#pragma once
#include "dx.h"
// Addresses are for runblack.exe 1.42
struct Mat { float m[12]; };                    // x' = m0 x + m3 y + m6 z + m9, ...
struct LandCell { u8 r,g,b,dark,alt,save; u16 flags; };
struct LandBlock { LandCell cells[17][17]; int index; float x,z; int gx,gz; };   // cells[x][z], 10 units apart
enum Scene { SC_NONE, SC_SKY, SC_REFLECT, SC_SEA, SC_LAND };
template<class T> static inline T& G(u32 a){ return *(T*)a; }
#define E_NEAR   G<float>(0xE839E0)
#define E_W2CLIP G<Mat>(0xEA9E40)
#define E_CAM    (&G<float>(0xEA1DB8))
#define E_SUN    (&G<float>(0xEA9E90))
#define E_HUNIT  G<float>(0xC3720C)
namespace eng { extern Scene scene; extern bool ok, hd, clay; bool Hook(u32 at,const void*to,void**orig,const char*sig,int n); void Init(); void Tick(); void BindSea(); void BindLand(); void BindFrame(); }
namespace mdl { void Install(); void Stats(); void Debris(); void DamageTick(); }
namespace ter { struct CB{float clip[4][4],light[4],fog[4],fogc[4],opt[4];}; void Fill(CB&c,bool mirror); bool On(); void Install(); void Update(const float* live); void Draw(bool mirror); void BindMaps(); ID3D11RenderTargetView* Atlas(); ID3D11RenderTargetView* Hole(); float Height(float x,float z); }
namespace gpu { bool ModelBegin(ID3D11Buffer*v,ID3D11Buffer*i,bool blend,bool skin=false); void ModelRange(ID3D11ShaderResourceView*t,u32 start,u32 n); void Terrain(ID3D11Buffer* v,ID3D11Buffer* i,ID3D11Buffer* inst,u32 ni,u32 n,bool mirror); }
