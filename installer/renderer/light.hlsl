// ---- the shared light (light.cpp). Everything in linear units; 1 = white paper under the noon sky and sun after exposure
cbuffer LT:register(b5){float4 Ldir,Lcol,Lsky,Lgnd,Lwx,Lwind,Lsun3,Lmoon3;row_major float4x4 Lclip[4];float4 Lcas;row_major float4x4 Linv;float4 Lcam,Lscr,Lmisc,Lmode;row_major float4x4 Lprev;};
// Ldir: towards the light, w 1 sun 0 moon. Lcol: its colour, w night. Lsky: sky from above, w exposure. Lgnd: from below, w evil. Lwx: cloud, haze, mist, wet. Lwind: xz offset, time, lightning
struct PO{float4 c:SV_Target0;float4 s:SV_Target1;}; // picture without direct sun, direct sun alone (both gamma encoded so blending looks as before)
static float gD=1;static float3 gS=0;
#define SUNL (Lcol.rgb*gD)
#define LS (L0*Lcol.rgb*gD)
float3 G_(float3 c){return pow(max(c,0),1/2.2);} float3 L_(float3 c){return pow(max(c,0),2.2);}
float3 tone(float3 x){x*=Lsky.w;{float l=dot(x,float3(.25,.60,.15));x=lerp(x,l*float3(.80,.96,1.22),Lcol.w*.6*(1-smoothstep(.15,.9,max(x.r,max(x.g,x.b))))*(1-.6*smoothstep(.3,.7,(x.r-x.g)/max(x.r,1e-4))));}const float a=2.51,b=.03,c=2.43,d=.59,e=.14;float3 h=saturate((x*(a*x+b))/(x*(c*x+d)+e));float l=dot(h,float3(.25,.65,.10));float gr=saturate((min(h.g,h.r*1.6)-h.b*1.25)*2.2)*(1-Lcol.w);return saturate(lerp(l.xxx,h,.98-.26*gr)*lerp(1,float3(.97,.985,1.06),gr));}
// tfog.w = -1: we are drawing into a shadow map (parallel projection)
#define PRJ(q) (tfog.w<-.5?float4(dot(tclip[0],q),dot(tclip[1],q),dot(tclip[2],q),1):float4(dot(tclip[0],q)+topt.z*dot(tclip[2],q),dot(tclip[1],q)-topt.w*dot(tclip[2],q),dot(tclip[2],q)-tclip[3].x,dot(tclip[2],q)))
// Lmode.x: 0 two pictures, 1 one picture (after the shadows), 2 straight to the screen (rooms, menus)
#define WRAP(n,T) PO n(T i){PO o;if(Lmode.x>.5){float4 q=F_##n(i);o.c=float4(G_(Lmode.x>1.5?tone(q.rgb):q.rgb),q.a);o.s=0;return o;}gD=0;float4 a=F_##n(i);gD=1;float4 b=F_##n(i);o.c=float4(G_(a.rgb),a.a);o.s=float4(G_(max(b.rgb-a.rgb,0)),a.a);return o;}
// things the original engine lights itself: take its light out, put ours in. key.w: 0 lit solid, 1 multiply blend, 2 plain, 3 additive or alpha blend
PO psw(P i){PO o;float4 c=ps(i);float m=key.w;o.c=o.s=c;if(m>.5&&m<1.5)return o;o.s=float4(0,0,0,c.a);if(m>1.5){o.c.rgb=G_(L_(c.rgb)*Lmisc.y*(m>2.5?.5:1));return o;}
 float3 a=L_(c.rgb)*Lmisc.x;o.c.rgb=G_(a*Lsky.rgb*.80);o.s.rgb=G_(a*Lcol.rgb*.62);return o;}
struct FV{float4 p:SV_Position;float2 u:TEXCOORD0;};
FV vfs(uint i:SV_VertexID){FV o;o.u=float2(i==1?2:0,i==2?2:0);o.p=float4(o.u*float2(2,-2)+float2(-1,1),0,1);return o;}
Texture2D fT0:register(t20);Texture2D fT1:register(t21);Texture2D<float> fD:register(t22);Texture2DArray<float> shT:register(t23);Texture2D tsT:register(t24);Texture2D aoT:register(t25);Texture2D fT2:register(t26);
SamplerState fP:register(s5);SamplerState fL:register(s6);SamplerComparisonState fC:register(s7);SamplerState fW:register(s8);
float zOf(float d){return Lcam.w/max(1-d,1e-7);}
float3 wOf(float2 uv,float d){float z=zOf(d);float3 c=float3((uv.x*2-1)*z,(1-uv.y*2)*z,z);return mul((float3x3)Linv,c)+float3(Linv[0].w,Linv[1].w,Linv[2].w);}
float3 rayOf(float2 uv){return normalize(mul((float3x3)Linv,float3(uv.x*2-1,1-uv.y*2,1)));}
float ign(float2 p){return frac(52.9829189*frac(dot(p,float2(.06711056,.00583715))));}
// materials that give the sun's part themselves (gS)
#define WRAP1(n,T) PO n(T i){PO o;gD=0;float4 a=F_##n(i);if(Lmode.x>.5){float3 q=a.rgb+gS;o.c=float4(G_(Lmode.x>1.5?tone(q):q),a.a);o.s=0;return o;}o.c=float4(G_(a.rgb),a.a);o.s=float4(G_(gS),a.a);return o;}
