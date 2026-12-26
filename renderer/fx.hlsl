// ---- sea, fire, smoke (loaded last)
static const float2 WD[9]={float2(.80,.60),float2(.95,.31),float2(.50,.87),float2(.99,-.10),float2(.28,.96),float2(.77,-.64),float2(-.12,.99),float2(.62,.78),float2(.90,-.44)};
float4 F_sea(Q i){float2 uv=i.p.xy*(Lmode.x>1.5?vp.xy*.5:Lscr.zw);float3 c=float3(uv.x*2-1,1-uv.y*2,1);float3 r=normalize(mul((float3x3)ctw,c));float t=min(r.y<-1e-4?-cam.y/r.y:1e5,1e5);float3 w=cam.xyz+r*t;float T=sun.w;float4 L=landAt(w.xz);bool inside=all(w.xz>0)&&all(w.xz<5120);float sh=inside?L.w:2000;float2 p=w.xz;float3 S=Ldir.xyz;
 float depth=sh<=0?.15:.25+sh*.045+sh*sh*.00055;depth=max(depth+(fbm(p/70)-.45)*min(depth,3),.1);if(scr.z>0&&inside){depth=max(-hgt(p,1),.05);sh=clamp(depth*14,0,900);}
 // swell: nine wave trains, faded out where a pixel cannot hold them
 float storm=Lmode.z,amp=(.60+1.1*storm)*lerp(.22,1,saturate(sh/260)),fp=t*Lscr.w*1.3/max(-r.y,.02);float2 q=p+(float2(fbm(p/230),fbm(p.yx/190+5))-.45)*46;float2 sl=0;float h=0,len=130,lost=0;
 [loop]for(int k=0;k<9;k++){float K=6.2832/len,a=len*.0052*amp;float f=saturate(len/fp*.35-.4);float ph=dot(WD[k],q)*K-T*sqrt(9.8*K)*.8+k*1.7;float s,o;sincos(ph,s,o);float cr=1+.45*s;sl+=WD[k]*(K*a*o*cr*f);h+=a*s*f;lost+=K*a*K*a*.5*(1-f);len*=.64;}
 float3 e=wv(p/31+T*float2(.03,-.021)),g=wv(p.yx/9.5+T*float2(-.05,.06)),g2=wv(p/3.4+T*float2(.09,.07));float d1=saturate(1.3-t/1500),d2=saturate(1.2-t/420),d3=saturate(1.2-t/110);sl+=(e.xy*.10*d1+g.yx*.10*d2+g2.xy*.07*d3)*(.55+.45*amp);lost+=.0035*(1-d1)+.004*(1-d2)+.0025;lost*=lerp(.5,1,saturate(sh/200));
 float3 n=normalize(float3(-sl.x,1,-sl.y)),v=-r;float nv=max(dot(n,v),.02);float rough=sqrt(lost*2);float F=.02+.98*pow(1-nv,5)/(1+rough*7);
 float3 cx=normalize(float3(ctw[0].x,ctw[1].x,ctw[2].x)),cy=normalize(float3(ctw[0].y,ctw[1].y,ctw[2].y));float2 ds=float2(dot(n.xz,cx.xz),-abs(sl.x+sl.y)*.30-dot(n.xz,cy.xz)*.5)*.42*saturate(.25+60/t);
 float3 refl=lin(grabT.SampleLevel(sc,uv+ds,clamp(1+rough*9,1,4)).rgb);
 // light under the surface
 float3 sky=Lsky.rgb,sn=Lcol.rgb*max(S.y,.05);float path=depth*(1+.7*(1-nv));float2 bp=p-r.xz/max(-r.y,.25)*depth*.6+sl*depth*1.6;float3 bed=albT.Sample(sw,float3(bp/22,4)).rgb*float3(1,.95,.82);
 float ca=min(noiT.SampleLevel(fW,float3(bp/21+T*.013,T*.02),0).g,noiT.SampleLevel(fW,float3(bp.yx/17-T*.011,T*.017+.4),0).g);ca=pow(saturate(1.55-ca*1.6),5)*1.6;float cd=exp(-depth*.22)*saturate(depth*1.2);
 float3 ab=exp(-path*float3(.44,.105,.075));float3 deep=lerp(float3(.012,.078,.096),float3(.004,.026,.050),saturate(depth/28));float3 bs=bed*.8*ab,dp=deep*(1-ab);
 float3 amb=(bs+dp)*sky*1.1;float3 dir=(bs*(1+ca*cd)+dp)*sn;float look=pow(saturate(dot(normalize(r.xz+1e-5),normalize(S.xz))),3);dir+=float3(.012,.16,.13)*Lcol.rgb*saturate(h*.55+.25)*(.10+.55*look)*(1-ab.g)*exp(-t/1400)*saturate(1-S.y*.6);
 float3 col=lerp(amb,refl,saturate(F));float3 gs=dir*(1-F);
 // sun and moon on the water
 {float3 H=normalize(S+v);float nh=saturate(dot(n,H)),a=clamp(rough*.9+.035,.035,.45);a*=a;float D=nh*nh*(a*a-1)+1;D=a*a/(3.1416*D*D);float Fh=.02+.98*pow(1-saturate(dot(v,H)),5);gs+=Lcol.rgb*3.14*min(D*Fh/(4*max(nv,.12)),60)*saturate(S.y*8+.1);}
 // foam: lace that breaks up, at the shore, rolling in, and on crests in wind
 float l1=noiT.SampleLevel(fW,float3(p/23+sl*.02,T*.012),0).g,l2=noiT.SampleLevel(fW,float3(p/6.5-T*.01,T*.03),0).g;float lace=smoothstep(.56,.34,l1*.45+l2*.55);float nz=fbm(p/6+T*.10)/.94;float ph2=sh*.15+T*.5+fbm(p/60)*6;
 float band=pow(saturate(sin(ph2)*.5+.5),6)*smoothstep(48,5,sh)*saturate(sh/4);float edge=smoothstep(8,-2,sh+(nz-.5)*7+sin(T*.5+fbm(p/80)*6)*2.6);float cap=smoothstep(.42,1.0,h/(.0052*300*max(amp,.2))+(nz-.5)*.5)*saturate(sh/200)*(.10+.9*storm);
 float2 qw=p+float2(fbm(p/31+3),fbm(p/27+11))*17;float c1=noiT.SampleLevel(fW,float3(qw/41+sl*.02,T*.010),0).g,c2=noiT.SampleLevel(fW,float3(qw.yx/11.3-T*.012,T*.025),0).g,c3=noiT.SampleLevel(fW,float3(qw/3.7,T*.04),0).g;float capf=cap*smoothstep(.60,.30,c1*.40+c2*.35+c3*.25)*smoothstep(.30,.65,fbm(p/90+T*.02)/.94);float foam=saturate(band*lace*.75+edge*(.25+.75*lace)*.9+capf*.7)*exp(-t/1600);col=lerp(col,.80*sky,foam);gs=lerp(gs,.80*sn,foam);
 float far=smoothstep(4500,32000,t);col=lerp(col,refl,far);gs*=1-far*.7;gS=gs;return float4(col,1);}
PO psea(Q i){PO o;gD=0;float4 a=F_sea(i);if(Lmode.x>.5){float3 q=a.rgb+gS;o.c=float4(G_(Lmode.x>1.5?tone(q):q),1);o.s=0;return o;}o.c=float4(G_(a.rgb),1);o.s=float4(G_(gS),1);return o;}
// ---- particles: the game moves them, we draw them. key.w = 10 + kind (1 flames, 2 smoke sheet, 3 fireball sheet, 4 old smoke sheet)
Texture2D<float> dcT:register(t34);
float3 burnC(float x,float3 tint,float white){float3 f=lerp(float3(1,.085,.004),float3(1,.175,.008),smoothstep(.15,.65,x));f=lerp(f,float3(1,.33,.03),smoothstep(.65,1.15,x));float3 own=lerp(tint,1,smoothstep(.7,1.1,x)*.7);return lerp(own,f,white)*x*(.55+.95*x*x);}
float4 pfx(P i):SV_Target{float K=key.w-10;bool pm=K>9;if(pm)K-=10; // pm: added light that also covers what is behind it
 float2 ce=floor(i.a*8),l=frac(i.a*8);float4 org=ps(i);bool flame=K<1.5,puff=(K>1.5&&K<2.5&&ce.y<4)||(K>2.5&&K<3.5&&ce.y>5)||(K>3.5&&ce.y<6),ball=K>2.5&&K<3.5&&ce.y<4;
 float3 w=wOf(i.p.xy*Lscr.zw,i.p.z);float2 lx=float2(ddx(i.a.x),ddy(i.a.x))*8,ly=float2(ddx(i.a.y),ddy(i.a.y))*8;float3 wx=ddx(w),wy=ddy(w);float S=(length(wx)+length(wy))/max(length(float2(lx.x,ly.x))+length(float2(lx.y,ly.y)),1e-5);S=exp2(round(log2(clamp(S,.2,64))*2)*.5);
 float z=zOf(i.p.z),soft=saturate((zOf(dcT.Load(int3(i.p.xy,0)))-z)/(S*.22)+.02);float T=Lwind.z,E=pow(1/max(Lsky.w,.1),.72)*.9;
 if(!flame&&!puff&&!ball){org.rgb=G_(L_(org.rgb)*Lmisc.y*(K>1.5&&K<2.5&&ce.y>4?2.2:1));return pm?float4(org.rgb*org.a,0):org;}
 float3 tint=L_(i.d.rgb);float mx=max(tint.r,max(tint.g,tint.b)),mn=min(tint.r,min(tint.g,tint.b));float3 tn=tint/max(mx,.02);float white=1-saturate((mx-mn)/max(mx,.02)*2-.4);if(tn.r>.95&&tn.g>tn.b)white=max(white,.85); // orange is fire; blue or green magic keeps its colour
 if(flame||ball){float sp=2.6*sqrt(S);float3 q=w/(S*float3(.95,1.9,.95));float n1=noiT.SampleLevel(fW,q-float3(0,T*sp/(S*1.9),0),0).b,n2=noiT.SampleLevel(fW,q*2.3-float3(.3,T*sp*1.5/(S*1.9)*2.3,.1),0).b,n3_=noiT.SampleLevel(fW,q*5.1-float3(0,T*sp*2/(S*1.9)*5.1,.2),0).g;
  float x;if(flame){float y=1-l.y;float a=(l.x-.5)*2+((n1-.5)*1.5+(n2-.5)*.7)*y*1.2;float wd=lerp(.50,.10,saturate(y*1.05))*smoothstep(-.02,.20,y);float b=1-abs(a)/max(wd,.02);x=saturate(b*1.1+.25)*(1.25-y*1.05)+(n1-.5)*1.5*y+(n2-.5)*.8+(n3_-.6)*.35-.10;x*=smoothstep(1,.78,y)*smoothstep(1,.7,abs(l.x-.5)*2)*smoothstep(0,.06,y);}
  else{float rr=length(l-.5)*2;x=(1.15-rr*1.25)+(n1-.5)*1.4+(n2-.5)*.9;x*=smoothstep(1,.72,rr);}
  x=saturate(x);if(ball)x*=.35+.62*smoothstep(.30,.70,n1*.55+n2*.45);float3 e=burnC(x,tn,white)*(ball?.62*min(E,.95):1.05*min(E,1.35));E=min(E,1.35);float2 sg=float2(l.x*7,l.y*7+T*3.1);float2 sc_=floor(sg);float3 hs=h3v(float3(sc_,floor(S*4)));float sd=length(frac(sg)-.25-.5*hs.xy);if(flame)e+=lerp(tn,float3(1,.45,.12),white)*step(.90,hs.z)*exp(-sd*sd*260)*3*E*smoothstep(0,.4,1-l.y)*smoothstep(1,.6,abs(l.x-.5)*2);
  float a=saturate(x*2.2)*i.d.a*soft;float cv=smoothstep(.03,.38,x)*saturate(i.d.a*2.5)*soft;return pm?float4(G_(e)*max(a,cv*.8),cv*.92):float4(G_(e),a);}
 float rr=length(l-.5)*2;float3 q=w/(S*1.25)-float3(0,T*.10,T*.05);float n1=noiT.SampleLevel(fW,q,0).r,n2=noiT.SampleLevel(fW,q*2.7,0).g,n3_=noiT.SampleLevel(fW,q*6.1,0).g;float dn=1.05-rr*1.35+(n1-.5)*1.5+(n2-.5)*.55+(n3_-.5)*.25;dn=smoothstep(0,.95,dn)*smoothstep(1,.6,rr);
 float3 X=normalize(float3(Linv[0].x,Linv[1].x,Linv[2].x)),Y=normalize(float3(Linv[0].y,Linv[1].y,Linv[2].y)),Z=normalize(float3(Linv[0].z,Linv[1].z,Linv[2].z));float2 b=(l-.5)*2+(float2(n1,n2)-.5)*.9;float3 N=normalize(X*b.x-Y*b.y-Z*sqrt(saturate(1.05-dot(b,b))));
 float sh=terSh(w)*cas1(w)*cloudSh(w);float mu=dot(-normalize(w-Lcam.xyz),-Ldir.xyz);float3 al=clamp(tint*(Lmode.x<1.5?lerp(1,Lmisc.x,.6):1),.035,.80);float wrap=saturate(dot(N,Ldir.xyz)*.6+.4);float3 li=Lsky.rgb*(.75+.35*N.y)+Lcol.rgb*sh*(wrap*.8+.5*pow(saturate(mu),4)*(1-dn));
 {[loop]for(uint k=0;k<min((uint)Lsun3.w,24u);k++){LP lp=lpT[k];if(lp.c.w<0)continue;float3 e=lp.p.xyz-w;float D=dot(e,e),R2=lp.p.w*lp.p.w;if(D<R2){float f=1-D/R2;li+=lp.c.rgb*f*f/(1+D*lp.c.w)*.8;}}}
 float pa=dn*i.d.a*.62*soft;float3 pc=G_(al*li);return pm?float4(pc*pa,0):float4(pc,pa);}
// ---- soft glow
float4 pglow(FV i):SV_Target{float2 t=Lscr.zw;float3 c=0;[loop]for(int k=0;k<4;k++){float2 o=float2(k&1,k>>1)*2-1;float3 q=L_(fT0.SampleLevel(fL,i.u+o*t,0).rgb)*Lsky.w;c+=min(q,24)/(1+max(q.r,max(q.g,q.b))*.12);}c*=.25;float m=max(c.r,max(c.g,c.b));return float4(c*smoothstep(.75,2.2,m),1);}
float3 glow(float2 u){float3 c=0;static const float W[6]={.10,.16,.20,.20,.18,.16};[loop]for(int m=1;m<7;m++){float2 t=Lscr.zw*exp2(m+1)*.75;float3 s=0;[loop]for(int k=0;k<4;k++){float2 o=float2(k&1,k>>1)*2-1;s+=fT1.SampleLevel(fL,u+o*t*.5,m).rgb;}c+=s*.25*W[m-1];}return c;}
float pdep(FV i):SV_Depth{return fT0.SampleLevel(fP,i.u,0).r;}
float4 ptone(FV i):SV_Target{float3 c;if(Lprev[3].z<.999){float2 t=Lscr.zw;float3 m=fT0.SampleLevel(fL,i.u,0).rgb,n=fT0.SampleLevel(fL,i.u-float2(0,t.y),0).rgb,s=fT0.SampleLevel(fL,i.u+float2(0,t.y),0).rgb,w=fT0.SampleLevel(fL,i.u-float2(t.x,0),0).rgb,e=fT0.SampleLevel(fL,i.u+float2(t.x,0),0).rgb;c=clamp(m+(m*4-n-s-w-e)*.22,min(m,min(min(n,s),min(w,e))),max(m,max(max(n,s),max(w,e))));c=L_(c);}else c=L_(fT0.SampleLevel(fP,i.u,0).rgb); // smaller picture: smooth enlargement, sharpened
 {float3 g=glow(i.u)*.30;g/=1+max(g.r,max(g.g,g.b))*2.2;c+=g/max(Lsky.w,.05);}c=G_(tone(c));if(Lprev[3].y>.5){float2 q=(i.u*Lscr.xy-float2(Lscr.x*.5,Lscr.y*.05))/(Lscr.y*.012);for(int k=0;k<3;k++){float2 e=abs(q-float2((k-1)*3,0));float m=max(e.x,e.y);if(m<1.2)c=m>.9?.02:k<Lprev[3].y-.5?float3(1,.82,.35):.12;}}return float4(c+(ign(i.p.xy)-.5)/255.,1);}
// ---- rain and snow (precip.cpp): three boxes of drops that wrap around the camera
cbuffer PR:register(b6){float4 Pm[3];float4 Pp;float4 Pg[121];};
struct RN{float4 p:SV_Position;float4 u:TEXCOORD0;};
RN vrain(uint v:SV_VertexID,uint n:SV_InstanceID){RN o;o.p=float4(2,2,2,1);o.u=0;bool sn=Pp.w>.5;uint L=n%3;float B=L==0?13:L==1?38:115;
 float3 h=h3v(float3(n%251+.5,(n/251)%239+.5,L*7+3.3)),g=h3v(float3(n%241+.5,(n/241)%233+.5,L*5+91.7));
 float3 vel=sn?float3(1.6+g.x,-(1.5+g.y*.9),.8*g.z):float3(2.2,-(15+3*g.y),1.0);float T=Lwind.z;float3 q=h*B+vel*T;if(sn)q.xz+=float2(sin(T*(1+g.x)+g.y*6.3),cos(T*(.8+g.z)+g.x*6.3))*.35;
 float3 r=(frac((q-Lcam.xyz)/B)-.5)*B,w=Lcam.xyz+r;int2 c=int2(floor((w.xz+(g.xy-.5)*80)/80+.5)-Pp.yz);if(any(c<0)||any(c>10))return o;float4 a=Pg[c.y*11+c.x];if(g.z>=(sn?a.y:a.x))return o;
 float d=length(r),z=dot(Pm[2].xyz,w)+Pm[2].w;if(z<.4)return o;float px=2*z/(length(Pm[1].xyz)*Lscr.y);uint i=v<3?v:v==3?2:v==4?1:3;float2 k=float2(i&1,i>>1)*2-1;float wd,al;float3 f=r/d,x,y;
 if(sn){float s=.013+.011*g.x;wd=max(s,px*.9);al=.9*min(1,s*s/(wd*wd)*2);x=normalize(cross(f,float3(0,1,0)))*wd;y=normalize(cross(f,x))*wd;}
 else{y=normalize(vel);x=normalize(cross(y,f));float s=.0055;wd=max(s,px*.65);al=.30*min(1,s/wd*1.7);x*=wd;y*=.20+.08*g.x+d*.005;}
 float e=max(abs(r.x),max(abs(r.y),abs(r.z)))/B;al*=smoothstep(.5,.40,e)*smoothstep(1.2,4,d);if(L>0)al*=smoothstep(.12,.22,e);
 float4 p=float4(w+x*k.x+y*k.y,1);o.p=float4(dot(Pm[0],p),dot(Pm[1],p),0,dot(Pm[2],p));o.p.z=o.p.w-Pp.x;o.u=float4(k,al,sn);return o;}
float4 prain(RN i):SV_Target{float a=i.u.z*(i.u.w>.5?smoothstep(1,.25,length(i.u.xy)):saturate(1.3-abs(i.u.x))*smoothstep(1,.55,abs(i.u.y)));float3 c=Lsky.rgb*(i.u.w>.5?1.05:.95)+Lcol.rgb*(i.u.w>.5?.30:.16)+(i.u.w>.5?0:.02);return float4(G_(c),a);}
