// Grass: real blades around the camera when it is close to green ground. Blades are made in the vertex shader (vgr in hd.hlsl)
// from the height map and the painted land colour; the CPU only picks 5 m tiles and how many blades each one gets.
#include "engine.h"
namespace lit{extern int quality;}
namespace gpu{bool GrassBegin(ID3D11Buffer*ix,ID3D11Buffer*inst);void GrassDraw(u32 blades,u32 first,u32 n);}
namespace grs{
static const float TS=5,FAR_=120;static const int MAXB=8192,MAXT=4096,NB=8;static Com<ID3D11Buffer> ix,inst;static float T[MAXT][4];static u32 cnt[NB];
static Com<ID3D11Query> dj[4],t0[4],t1[4];static bool used[4];static u32 fr;static double sum,top;static u32 ns,lastT,lastB;
static void Init(){std::vector<u16> v;for(int b=0;b<MAXB;b++){int a=b*7;for(int k:{0,1,2,2,1,3,2,3,4,4,3,5,4,5,6})v.push_back(a+k);}D3D11_BUFFER_DESC d={(u32)v.size()*2,D3D11_USAGE_IMMUTABLE,D3D11_BIND_INDEX_BUFFER,0,0,0};D3D11_SUBRESOURCE_DATA s={v.data()};gpu::dev->CreateBuffer(&d,&s,ix.put());
  d={sizeof T,D3D11_USAGE_DYNAMIC,D3D11_BIND_VERTEX_BUFFER,D3D11_CPU_ACCESS_WRITE,0,0};gpu::dev->CreateBuffer(&d,nullptr,inst.put());
  for(int i=0;i<4;i++){D3D11_QUERY_DESC q={D3D11_QUERY_TIMESTAMP_DISJOINT,0};gpu::dev->CreateQuery(&q,dj[i].put());q.Query=D3D11_QUERY_TIMESTAMP;gpu::dev->CreateQuery(&q,t0[i].put());gpu::dev->CreateQuery(&q,t1[i].put());}}
static void Read(int i){if(!used[i])return;used[i]=false;D3D11_QUERY_DATA_TIMESTAMP_DISJOINT d;UINT64 a,b;if(gpu::ctx->GetData(dj[i],&d,sizeof d,0)!=S_OK||gpu::ctx->GetData(t0[i],&a,8,0)!=S_OK||gpu::ctx->GetData(t1[i],&b,8,0)!=S_OK||d.Disjoint)return;
  double ms=(b-a)*1000./d.Frequency;sum+=ms;top=std::max(top,ms);if(++ns==300){Log("grass: %u tiles, %u blades, GPU %.2f ms average, %.2f ms worst",lastT,lastB,sum/ns,top);ns=0;sum=top=0;}}
// share of the full density at a distance; the shader uses the same curve
static float Dens(float d){return d<14?1.f:d>=FAR_?0.f:powf(14/d,1.6f);}
void Draw(){const float*c=E_CAM;if(c[0]<-FAR_||c[2]<-FAR_||c[0]>5120+FAR_||c[2]>5120+FAR_)return;float g=ter::Height(c[0],c[2]);if(c[1]-std::max(g,0.f)>FAR_*1.6f)return;if(!ix)Init();
  const Mat&M=E_W2CLIP;float pl[4][4];for(int i=0;i<4;i++){float s=i&1?-1.f:1.f;int k=i>>1;for(int j=0;j<4;j++)pl[i][j]=M.m[j*3+2]+s*M.m[j*3+k];}
  struct Tl{float x,z;int b;};static std::vector<Tl> v;v.clear();int x0=std::max(0,(int)((c[0]-FAR_)/TS)),x1=std::min(1023,(int)((c[0]+FAR_)/TS)),z0=std::max(0,(int)((c[2]-FAR_)/TS)),z1=std::min(1023,(int)((c[2]+FAR_)/TS));memset(cnt,0,sizeof cnt);
  for(int z=z0;z<=z1;z++)for(int x=x0;x<=x1;x++){float X=x*TS+TS/2,Z=z*TS+TS/2,y=ter::Height(X,Z);if(y<.3f)continue;float dx=std::max(fabsf(X-c[0])-TS/2,0.f),dz=std::max(fabsf(Z-c[2])-TS/2,0.f),dy=std::max(fabsf(y-c[1])-2.f,0.f),d=sqrtf(dx*dx+dy*dy+dz*dz);if(d>=FAR_)continue;
    bool in=true;for(auto&p:pl){float l=sqrtf(p[0]*p[0]+p[1]*p[1]+p[2]*p[2]);if(p[0]*X+p[1]*y+p[2]*Z+p[3]<-5.5f*l){in=false;break;}}if(!in)continue;
    float q=Dens(d);int b=0;while(b<NB-1&&q<=1.f/(2<<b))b++;b=std::min(b+2-lit::quality,NB-1);v.push_back({x*TS,z*TS,b});cnt[b]++;}
  if(v.empty())return;u32 of[NB],n=0;for(int b=0;b<NB;b++){of[b]=n;n+=cnt[b];}if(n>MAXT)return;u32 at[NB];memcpy(at,of,sizeof at);for(auto&t:v){float*o=T[at[t.b]++];o[0]=t.x;o[1]=t.z;o[2]=TS;o[3]=FAR_;}
  D3D11_MAPPED_SUBRESOURCE m;if(FAILED(gpu::ctx->Map(inst,0,D3D11_MAP_WRITE_DISCARD,0,&m)))return;memcpy(m.pData,T,n*16);gpu::ctx->Unmap(inst,0);if(!gpu::GrassBegin(ix,inst))return;
  int i=fr++&3;Read(i);gpu::ctx->Begin(dj[i]);gpu::ctx->End(t0[i]);lastT=n;lastB=0;for(int b=0;b<NB;b++)if(cnt[b]){gpu::GrassDraw(MAXB>>b,of[b],cnt[b]);lastB+=(MAXB>>b)*cnt[b];}gpu::ctx->End(t1[i]);gpu::ctx->End(dj[i]);used[i]=true;}
}
