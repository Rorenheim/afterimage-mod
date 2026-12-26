// ---- passes over the whole picture (after hd.hlsl, whose helpers they use)
float4 pshl(MV i):SV_Target{if(oa.w>-1e8)clip(oa.w-i.w.y);if(i.uv.z>.5){if(ob.w>0||oc.x>0){float bn=n3(i.op*.75)*.62+n3(i.op*2.6)*.24+n3(i.op*11)*.14;clip(bn*.9+.08-max(oc.x*.95,ob.w*1.5));}clip(leafT.Sample(sw,i.uv.xy).a-.38);}return 0;}
struct SQ{float4 p:SV_Position;float2 a:TEXCOORD0;};
SQ vsls(V i){SQ o;float z=Lcam.w/max(i.p.w,1e-9);float3 c=float3(((i.p.x+0.5)*Lscr.z*Lprev[3].z*2-1)*z,(1-(i.p.y+0.5)*Lscr.w*Lprev[3].z*2)*z,z);float4 w=float4(mul((float3x3)Linv,c)+float3(Linv[0].w,Linv[1].w,Linv[2].w),1);o.p=float4(dot(tclip[0],w),dot(tclip[1],w),dot(tclip[2],w),1);o.a=i.a;return o;}
float4 psls(SQ i):SV_Target{clip(t0.Sample(fW,i.a).a-.4);return 0;}
// sunlight and picture together, for reflections in the sea
float4 pgrab(FV i):SV_Target{return float4(G_(L_(fT0.SampleLevel(fP,i.u,0).rgb)+L_(fT1.SampleLevel(fP,i.u,0).rgb)),1);}
// how high the shadow of the mountains reaches above each point, and how far away its edge is
float4 ptsh(FV i):SV_Target{float2 xz=i.u*5120;float el=max(Ldir.y,.012)/max(length(Ldir.xz),1e-3);float2 d=normalize(Ldir.xz);float best=-100,at=1,t=6;[loop]for(int k=0;k<150;k++){float2 q=xz+d*t;if(any(q<0)||any(q>5120)||t*el>330)break;float h=hgt(q,clamp(log2(t*.02),0,4))-t*el;if(h>best){best=h;at=t;}t*=1.032;t+=2.2;}return float4(best,at,0,0);}
float terSh(float3 w){if(any(w.xz<0)||any(w.xz>5120)||Lmisc.z<.5)return 1;float2 s=tsT.SampleLevel(fL,w.xz/5120,0).rg;float r=max(.35,s.y*.013);return smoothstep(-r,r,w.y+.35-s.x);}
static const float2 PD[16]={float2(-.94,-.40),float2(.95,-.77),float2(-.09,-.93),float2(.34,.29),float2(-.92,.46),float2(-.82,-.88),float2(-.38,.28),float2(.97,.76),float2(.44,-.98),float2(.54,-.47),float2(-.26,-.42),float2(.79,.19),float2(-.24,1.0),float2(-.81,.91),float2(.20,.79),float2(.14,-.14)};
float casSh(float3 w,float3 n,float2 px){float nl=saturate(dot(n,Ldir.xyz));float a=ign(px)*6.2832;float2x2 R=float2x2(cos(a),-sin(a),sin(a),cos(a));
 [loop]for(int c=0;c<4;c++){float tx=Lcas[c];float4 q=float4(w+n*tx*(1.2+2.2*(1-nl))+Ldir.xyz*(.10+tx*1.5),1);float3 s=float3(dot(Lclip[c][0],q),dot(Lclip[c][1],q),dot(Lclip[c][2],q));if(any(abs(s.xy)>.97)||s.z>1)continue;float2 uv=s.xy*float2(.5,-.5)+.5;
  float inv=1/(tx*Lmisc.w),dep=length(Lclip[c][2].xyz);float bz=0,bn=0,wd=min(1.3*inv,.02);[loop]for(int k=0;k<8;k++){float sr=(k+.3)/7.3,sa=a+k*2.4;float z=shT.SampleLevel(fP,float3(uv+float2(cos(sa),sin(sa))*sr*sr*wd,c),0); /* denser near the middle, or small casters are missed and show as dots */if(z<s.z-tx*dep){bz+=z;bn++;}}
  if(bn<.5)return 1;float gap=(s.z-bz/bn)/dep;float r=clamp(gap*.045*inv,.9/Lmisc.w,.02);float v=0;[loop]for(int j=0;j<16;j++)v+=shT.SampleCmpLevelZero(fC,float3(uv+mul(R,PD[j])*r,c),s.z);v/=16;
  float ed=c==3?smoothstep(.97,.85,max(abs(s.x),abs(s.y))):1;return lerp(1,v,ed);}
 return 1;}
float3 nOf(float2 uv,float3 w){float2 t=Lscr.zw;float d0=fD.SampleLevel(fP,uv,0);float z0=zOf(d0),l=zOf(fD.SampleLevel(fP,uv-float2(t.x,0),0)),r=zOf(fD.SampleLevel(fP,uv+float2(t.x,0),0)),u=zOf(fD.SampleLevel(fP,uv-float2(0,t.y),0)),b=zOf(fD.SampleLevel(fP,uv+float2(0,t.y),0));
 float3 dx,dy;if(abs(l-z0)<abs(r-z0)){float2 q=uv-float2(t.x,0);dx=w-wOf(q,fD.SampleLevel(fP,q,0));}else{float2 q=uv+float2(t.x,0);dx=wOf(q,fD.SampleLevel(fP,q,0))-w;}
 if(abs(u-z0)<abs(b-z0)){float2 q=uv-float2(0,t.y);dy=w-wOf(q,fD.SampleLevel(fP,q,0));}else{float2 q=uv+float2(0,t.y);dy=wOf(q,fD.SampleLevel(fP,q,0))-w;}
 float3 n=normalize(cross(dx,dy)+1e-12);return dot(n,Lcam.xyz-w)<0?-n:n;}
// contact shade: how much of the sky nearby things hide
float4 pao(FV i):SV_Target{float d=fD.SampleLevel(fP,i.u,0);if(d>=.99999)return 1;float3 w=wOf(i.u,d),n=nOf(i.u,w);float z=zOf(d);float R=clamp(z*.05,.6,9);float rs=R/z*length(float2(Linv[0].x,Linv[1].x));float px=R/(z*max(length(mul((float3x3)Linv,float3(1,0,0))),1e-4))*.5;
 float a=ign(i.p.xy)*6.2832,o=0;[loop]for(int k=0;k<14;k++){float r=sqrt((k+.5)/14.),t=a+k*2.39996;float2 u=i.u+float2(cos(t),sin(t)*Lscr.x/Lscr.y)*r*px;if(any(u<0)||any(u>1))continue;float3 q=wOf(u,fD.SampleLevel(fP,u,0))-w;float l=length(q);float h=dot(q/max(l,1e-4),n);o+=saturate(h-.08-.002*z/R)*saturate(1.6-l/R*1.2)*step(l,R*2);}
 return float4(pow(saturate(1-o/14*2.3),1.25),z,0,0);}
float4 paob(FV i):SV_Target{float2 c=fT0.SampleLevel(fP,i.u,0).rg;float s=0,k=0;float2 t=Lscr.zw*Lprev[3].x;[loop]for(int y=-2;y<2;y++)[loop]for(int x=-2;x<2;x++){float2 v=fT0.SampleLevel(fP,i.u+(float2(x,y)+.5)*t,0).rg;float g=exp(-abs(v.y-c.y)/(c.y*.02+.05));s+=v.x*g;k+=g;}return float4(k>.01?s/k:c.x,c.y,0,0);}
// ---- air between us and things: haze, mist in low places, sun shafts
float cas1(float3 w){float4 q=float4(w,1);[loop]for(int c=0;c<4;c++){float3 s=float3(dot(Lclip[c][0],q),dot(Lclip[c][1],q),dot(Lclip[c][2],q));if(any(abs(s.xy)>.97)||s.z>1)continue;return shT.SampleCmpLevelZero(fC,float3(s.xy*float2(.5,-.5)+.5,c),s.z-.0005);}return 1;}
float mist(float3 w,float n){bool in_=all(w.xz>0)&&all(w.xz<5120)&&Lmisc.z>.5;float g=0,v=.35;if(in_){g=max(hgt(w.xz,3),0);v=saturate((fT2.SampleLevel(fL,w.xz/5120,2).g*255-128)/127*40/14+.12);}float h=max(w.y-g,0);return Lwx.z*.013*(v*exp(-h/11)+.10*exp(-w.y/40))*saturate(n*2.1-.45);}
float4 pfog(FV i):SV_Target{float d=fD.SampleLevel(fP,i.u,0);float3 r=rayOf(i.u);bool sky=d>=.99999;float D=sky?(r.y<-1e-4?-Lcam.y/r.y:9000):distance(wOf(i.u,d),Lcam.xyz);bool open=sky&&r.y>=-1e-4;D=min(D,60000);
 float3 hz=normalize(float3(r.x,max(r.y,.02),r.z));float3 A=skyOf(hz);float mu=dot(r,Ldir.xyz);float3 M=Lsky.rgb*.95;float3 Ms=Lcol.rgb*3.14*(hg(mu,.55)+.05);float M1=min(D,2600);float sg=.000048*(Lwx.y+evl()*2)*(open?0:1),T=1;float3 C=0;float j=frac(ign(i.p.xy)+Lmode.y*.618),pt=0;const int N=20;
 [loop]for(int k=0;k<N;k++){float t=(k+1)/(float)N;t=t*t*M1;float tm=lerp(pt,t,j),dt=t-pt;pt=t;float3 w=Lcam.xyz+r*tm;if(w.y<-2)break;float n=noiT.SampleLevel(fW,(w+float3(Lwind.x*.25,0,Lwind.y*.25))/float3(420,160,420),0).r;float a=sg*exp(-max(w.y,0)/480),m=mist(w,n);if(a+m<1e-7)continue;float s=terSh(w)*cas1(w)*cloudSh(w);float x=exp(-(a+m)*dt);C+=T*(1-x)*(a*A*(.38+.62*s)+m*(M+Ms*s))/(a+m);T*=x;}
 if(!open&&D>M1){float y0=max(Lcam.y+r.y*M1,0),L=D-M1,q=abs(r.y)*L/480;float od=sg*exp(-y0/480)*L*(q>1e-3?(r.y>0?(1-exp(-q))/q:min((exp(min(q,8))-1)/q,exp(y0/480))):1);float x=exp(-od);C+=T*(1-x)*A;T*=x;}
 return float4(C,T);}
float4 pfogb(FV i):SV_Target{float cz=fT1.SampleLevel(fP,i.u,0).g;float4 s=0;float k=0;float2 t=Lscr.zw*Lprev[3].x;[loop]for(int y=-2;y<2;y++)[loop]for(int x=-2;x<2;x++){float2 u=i.u+(float2(x,y)+.5)*t*1.0;float z=fT1.SampleLevel(fP,u,0).g;float g=exp(-abs(z-cz)/(cz*.05+.1))+1e-5;s+=fT0.SampleLevel(fP,u,0)*g;k+=g;}return s/k;}
struct LP{float4 p,c;};StructuredBuffer<LP> lpT:register(t27);
float4 pres(FV i):SV_Target{float d=fD.SampleLevel(fP,i.u,0);float3 c=L_(fT0.SampleLevel(fP,i.u,0).rgb),s=L_(fT1.SampleLevel(fP,i.u,0).rgb);float3 r=rayOf(i.u);bool sky=d>=.99999;float3 w=wOf(i.u,d);if(sky&&r.y>=-1e-4){float4 f=fogT.SampleLevel(fL,i.u,0);return float4(G_((c+s)*f.a+f.rgb),1);}if(sky)w=Lcam.xyz-r*(Lcam.y/r.y);
 float3 n=nOf(i.u,w);float2 ao=0;float4 fg=0;{float2 t=Lscr.zw*Lprev[3].x,q=i.u/t-.5;float2 f=frac(q);q=(floor(q)+.5)*t;float z=zOf(d),k=0;[loop]for(int j=0;j<4;j++){float2 e=float2(j&1,j>>1);float2 v=aoT.SampleLevel(fP,q+e*t,0).rg;float g=(e.x?f.x:1-f.x)*(e.y?f.y:1-f.y)*exp(-abs(v.y-z)/(z*.02+.05))+1e-5;ao.x+=v.x*g;fg+=fogT.SampleLevel(fP,q+e*t,0)*g;k+=g;}ao.x/=k;fg/=k;}
 if(Lmisc.z>.5&&all(w.xz>0)&&all(w.xz<5120)){float v=fT2.SampleLevel(fL,w.xz/5120,0).r;v=lerp(v,1,saturate((w.y-hgt(w.xz,0))/40));c*=v+(1-v)*saturate(Lgnd.rgb/Lsky.rgb);}
 float sh=max(s.r,max(s.g,s.b))>1e-5?terSh(w)*casSh(w,n,i.p.xy)*cloudSh(w):1;
 float3 alb=c/max(Lsky.rgb*1.1,1e-3),pl=0;{float m=max(alb.r,max(alb.g,alb.b));alb=lerp(alb*min(1,.42/max(m,1e-3)),float3(.30,.215,.145),saturate(m*1.6-.9));} // glowing surfaces: their own colour is unknown, take wood
float bo=1,gh=Lmisc.z>.5?hgt(w.xz,0):-1e9;if(Lmisc.z<.5)gh=w.y;[loop]for(uint k=0;k<(uint)Lsun3.w;k++){LP q=lpT[k];float3 e=q.p.xyz-w;float D=dot(e,e);float R2=q.p.w*q.p.w;if(D>R2)continue;if(q.c.w<0){float gy=w.y-gh;float gl=.9*q.c.x+.6;if(gy<gl)bo*=1-.78*(1-smoothstep(0,gl,gy))*saturate(dot(float3(0,1,0),e/sqrt(D+1e-4))+.1)*saturate(q.c.x*q.c.x*1.5/D)*saturate(1.3*(1-D/R2));continue;}float f=1-D/R2;pl+=q.c.rgb*f*f/(1+D*q.c.w)*(.35+.65*saturate(dot(n,e/sqrt(D+1e-4))));}
 {float wt=Lwx.w*saturate(n.y*1.5)*(sky?0:1);c*=1-.32*wt;s*=1-.32*wt;}{float m=max(pl.r,max(pl.g,pl.b))*Lsky.w;pl*=1/(1+m*m*1.5/(1+m*.5));}c=c*ao.x*bo+s*sh+alb*pl*ao.x;c=c*fg.a+fg.rgb;return float4(G_(c),1);}
WRAP1(pter,TV)
WRAP(pmod,MV)
WRAP1(pgr,GV)
WRAP(pcit,CV)
WRAP(pctr,RV)
WRAP(pct4,C4)
WRAP(peye,EV)
WRAP(pland,Q)
