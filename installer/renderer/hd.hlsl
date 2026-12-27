// HD world shaders, appended to the base shader. t3 screen before the sea, t4 land map, t5/t6 ground scans, t7 waves
cbuffer F:register(b1){row_major float4x4 ctw;float4 cam,sun,scr,gmean[8];};
Texture2D grabT:register(t3);Texture2D landT:register(t4);Texture2DArray albT:register(t5);Texture2DArray nrmT:register(t6);Texture2D waveT:register(t7);SamplerState sw:register(s3);SamplerState sc:register(s4);
struct Q{float4 p:SV_Position;float4 d:COLOR0;float4 s:COLOR1;float2 a:TEXCOORD0;float2 b:TEXCOORD1;float3 w:TEXCOORD2;};
Q vsw(V i){Q o;P q=vs(i);o.p=q.p;o.d=q.d;o.s=q.s;o.a=q.a;o.b=q.b;float z=cam.w/max(i.p.w,1e-9);float3 c=float3(((i.p.x+0.5)*vp.x-1)*z,(1-(i.p.y+0.5)*vp.y)*z,z);o.w=mul((float3x3)ctw,c)+float3(ctw[0].w,ctw[1].w,ctw[2].w);return o;}
float hash(float2 p){return frac(sin(dot(p,float2(127.1,311.7)))*43758.5453);}
float vnoise(float2 p){float2 i=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(hash(i),hash(i+float2(1,0)),f.x),lerp(hash(i+float2(0,1)),hash(i+1),f.x),f.y);}
float fbm(float2 p){return vnoise(p)*.5+vnoise(p*2.03+7)*.25+vnoise(p*4.1+3)*.125+vnoise(p*8.3)*.0625;}
float3 lin(float3 c){return pow(max(c,0),2.2);} float3 gam(float3 c){return pow(max(c,0),1/2.2);}
float4 landAt(float2 xz){return landT.SampleLevel(sc,xz/5120+0.5/512,0);}
float3 wv(float2 p){return waveT.Sample(sw,p).xyz*2-1;}
// ---- HD island. t8 painted colour, t9 heights, t10 changes made by the game
cbuffer TC:register(b2){row_major float4x4 tclip;float4 tlight,tfog,tfogc,topt;};
Texture2D atlT:register(t8);Texture2D hgtT:register(t9);Texture2D delT:register(t10);
float hgt(float2 xz,float mip){return hgtT.SampleLevel(sc,xz/5120+.5/4096,mip).r*512-64+delT.SampleLevel(sc,xz/5120+.5/512,0).r;}
float4 F_psea(Q i){
 float2 uv=(i.p.xy)*vp.xy*.5;float3 c=float3(uv.x*2-1,1-uv.y*2,1);float3 r=normalize(mul((float3x3)ctw,c));
 float t=r.y<-1e-4?-cam.y/r.y:1e5;t=min(t,1e5);float3 w=cam.xyz+r*t;float T=sun.w;float4 L=landAt(w.xz);
 bool inside=all(w.xz>0)&&all(w.xz<5120);float sh=inside?L.w:2000;
 // waves: four scrolling layers, calmer near the shore and far away
 float2 p=w.xz;float3 a=wv(p/310+T*float2(.006,.003)),b=wv(p.yx/97+T*float2(-.011,.013)),e=wv(p/31+T*float2(.03,-.021)),g=wv(p.yx/9.5+T*float2(-.05,.06));
 float2 sl=a.xy*.10+b.yx*.12+e.xy*.13+g.yx*.09;sl*=lerp(.45,1,saturate(sh/120));sl/=1+t*.0011;
 float3 n=normalize(float3(-sl.x,1,-sl.y));float nv=saturate(dot(n,-r));float fr=.02+.98*pow(1-nv,5);fr/=1+4*length(sl)*(1-saturate(t/4000));
 // reflection: the engine already painted the mirrored world here
 float3 cx=float3(ctw[0].x,ctw[1].x,ctw[2].x),cy=float3(ctw[0].y,ctw[1].y,ctw[2].y);float2 ds=float2(dot(n.xz,normalize(cx).xz),-abs(sl.x+sl.y)*.35-dot(n.xz,normalize(cy).xz)*.5);
 float3 refl=lin(grabT.SampleLevel(sc,uv+ds*float2(.35,.35)*saturate(.25+60/t),1.5).rgb);
 float3 light=Lsky.rgb+SUNL*Ldir.y*.8;float day=saturate(dot(light,.333));
 // under the surface: sand seen through the water, then deep colour
 float depth=sh<=0?.15:.25+sh*.045+sh*sh*.00055;depth+=(fbm(p/70)-.45)*min(depth,3);depth=max(depth,.1);if(scr.z>0&&inside){float bed=-hgt(w.xz,1);depth=max(bed,.05);sh=clamp(bed*14,0,900);}float path=depth*(1+.6*(1-nv));
 float2 bp=p-r.xz/max(-r.y,.25)*depth*.6+sl*depth*2;float3 bed=albT.Sample(sw,float3(bp/22,4)).rgb*float3(1.0,.95,.82);
 float cs=wv(bp/17+T*.03).z*wv(bp.yx/13-T*.027).z;bed*=.85+saturate(cs)*3.5*exp(-depth*.25)*day;
 float3 absb=exp(-path*float3(.42,.115,.085));float3 deep=lerp(float3(.010,.075,.105),float3(.004,.030,.062),saturate(depth/30));
 float3 body=(bed*.8*absb+deep*(1-absb))*light;body+=float3(.01,.09,.085)*saturate(b.z+e.z*.5)*.35*light*exp(-t/900);
 float3 col=lerp(body,refl,saturate(fr));
 float3 h=normalize(sun.xyz-r);float sp=pow(saturate(dot(n,h)),lerp(900,140,saturate(t/2500)));col+=sp*SUNL*5*(.15+fr*2);
 // foam: a few bands rolling towards the shore, broken up by noise, and small caps
 float nz=fbm(p/6+T*.10)/.94,nf=fbm(p/1.3-T*.16)/.94;float lace=saturate(1-abs(nz*2-1)*2.2)*.6+nf*.6;float ph=sh*.16+T*.5+fbm(p/60)*6;float band=pow(saturate(sin(ph)*.5+.5),5)*smoothstep(45,4,sh);float edge=smoothstep(7,-3,sh+(nz-.5)*7+sin(T*.5+fbm(p/80)*6)*2.5);
 float foam=band*smoothstep(.35,1.0,lace)*.45+edge*smoothstep(.15,.95,lace)*.8;foam+=smoothstep(.45,.9,a.z*.45+b.z*.6)*smoothstep(.5,.85,lace)*.4*saturate(sh/200)*exp(-t/900);
 col=lerp(col,.82*light,saturate(foam)*exp(-t/1500));
 col=lerp(col,refl,smoothstep(3500,30000,t));
 return float4(col,1);}
struct Ly{float3 c;float3 n;float h;float r;};
Ly ground(float l,float2 u){Ly o;float4 a=albT.Sample(sw,float3(u,l)),n=nrmT.Sample(sw,float3(u,l));o.c=a.rgb/max(gmean[l].rgb,.01);o.h=a.a;o.r=n.z;float2 q=n.xy*2-1;o.n=float3(q.x,sqrt(saturate(1-dot(q,q))),-q.y);return o;}
Ly gG(float l,float2 u,float2 x,float2 y){Ly o;float4 a=albT.SampleGrad(sw,float3(u,l),float3(x,0),float3(y,0)),n=nrmT.SampleGrad(sw,float3(u,l),float3(x,0),float3(y,0));o.c=a.rgb/max(gmean[l].rgb,.01);o.h=a.a;o.r=n.z;float2 q=n.xy*2-1;o.n=float3(q.x,sqrt(saturate(1-dot(q,q))),-q.y);return o;}
Ly mixl(Ly a,Ly b,float k){float x=k*2-1+(b.h-a.h)*.9*(1-abs(k*2-1));k=smoothstep(-.18,.18,x);Ly o;o.c=lerp(a.c,b.c,k);o.n=lerp(a.n,b.n,k);o.h=lerp(a.h,b.h,k);o.r=lerp(a.r,b.r,k);return o;}
float4 F_pland(Q i){
 float4 m=t0.Sample(s0,i.a),mb=t0.SampleBias(s0,i.a,4.5);float cov=m.a;m.rgb=lerp(mb.rgb/max(mb.a,.08),m.rgb/max(m.a,.08),.30*saturate(m.a*2-.6));m.rgb=saturate(m.rgb);float3 w=i.w;float d=distance(w,cam.xyz);float4 L=landAt(w.xz);float3 N=normalize(float3(-L.y,1,-L.z));
 float3 mac=lin(m.rgb);float lum=dot(mac,float3(.3,.59,.11));float mx=max(m.r,max(m.g,m.b)),mn=min(m.r,min(m.g,m.b)),sat=(mx-mn)/max(mx,.02);float green=saturate((m.g-max(m.r*.93,m.b))*9);
 float n1=fbm(w.xz/37),n2=fbm(w.xz/9+11);float2 u=w.xz+(n2-.45)*3;
 Ly g=mixl(ground(0,u/7.3),ground(1,u.yx/31),saturate(n1*1.8-.35));Ly far=ground(1,u/83);g.c=lerp(g.c,g.c*lerp(1,far.c,.6),saturate(d/250));
 float dry=(1-green);float sand=saturate(smoothstep(.35,.75,dry+(n2-.45)*.5)*smoothstep(16,3,w.y));float steep=smoothstep(.80,.62,N.y+(n2-.45)*.22);float bare=saturate(dry*smoothstep(6,16,w.y)*.8);float snow=smoothstep(.55,.75,mn)*smoothstep(.25,.1,sat);
 g=mixl(g,ground(4,u/12),sand);
 // cliffs are projected from the sides
 float3 bw=pow(abs(N),4);bw/=bw.x+bw.z+1e-4;float2 wp=float2(fbm(w.xz/61+w.y/47),fbm(w.zx/83-w.y/71+5))*46;Ly rx=ground(2,(float2(w.z,-w.y)+wp)/47),rz=ground(2,(float2(w.x,-w.y)+wp)/47);Ly bx=ground(2,(float2(w.z,-w.y*.8)-wp)/171),bz=ground(2,(float2(w.x,-w.y*.8)-wp)/171);Ly fx=ground(3,float2(w.z,-w.y)/13),fz=ground(3,float2(w.x,-w.y)/13);
 Ly k;k.n=float3(0,1,0);float fk=.35+.4*saturate(d/600);k.c=lerp(lerp(rx.c,rz.c,bw.z),lerp(bx.c,bz.c,bw.z),fk);k.h=lerp(rx.h,rz.h,bw.z);k.r=.8;float3 fc=lerp(fx.c,fz.c,bw.z);k.c*=lerp(1,dot(fc,.333),.65*exp(-d/220));float2 kn=lerp(rx.n.xz,rz.n.xz,bw.z)+.6*lerp(fx.n.xz,fz.n.xz,bw.z)*exp(-d/220);
 float3 tx=normalize(cross(N,float3(0,1,.001))),ty=cross(tx,N);
 g=mixl(g,ground(1,u/19),bare*(1-steep));Ly o=mixl(g,k,steep);o=mixl(o,ground(5,u/15),snow);
 float str=1.0/(1+d*.0025);float3 dn=normalize(N+str*(1-steep)*float3(o.n.x,0,o.n.z)*1.1+str*steep*(tx*kn.x+ty*kn.y)*1.3);
 // colour: scan detail tinted by the original land colour
 float3 tint=mac/max(lum,.004);float3 dc=o.c;float dl=dot(dc,float3(.3,.59,.11));float3 al=mac*lerp(dl.xxx,dc,.45);al=lerp(al,dot(al,float3(.3,.59,.11)).xxx,.18+.12*steep);al*=lerp(.72,1.12,o.h);
 float wet=smoothstep(3.2,.4,w.y+n2)*step(-20,L.w);al*=lerp(1,.55,wet);
 float3 S=sun.xyz;float l0=.42+.58*saturate(dot(N,S)),l1=.42+.58*saturate(dot(dn,S));float3 light=lerp(.55,1,saturate(dot(lin(i.d.rgb),.333)*Lmisc.x*1.4))*(Lsky.rgb*(.6+.4*dn.y)+SUNL*saturate(dot(dn,S)));
 float3 col=al*light*1.08;float3 v=normalize(cam.xyz-w),h=normalize(v+S);float gl=lerp(1-o.r*.8,.75,wet);col+=light*pow(saturate(dot(dn,h)),lerp(12,90,gl))*gl*gl*.22;

 return float4(col,i.d.a*cov);}

struct TV{float4 p:SV_Position;float3 w:TEXCOORD0;};
TV vter(float2 g:POSITION,float4 n:NODE){TV o;float st=n.z/64;float2 xz=n.xy+g*st;float r=n.z*2.2;float d0=distance(float3(xz.x,hgt(xz,n.w)*topt.x,xz.y),cam.xyz);float m=saturate((d0/(r*2)-.72)/.24);
 xz-=frac(g*.5)*2*st*m;float y=hgt(xz,n.w+m)*topt.x;o.w=float3(xz.x,y,xz.y);float4 p=float4(o.w,1);o.p=PRJ(p);return o;}
Q vatl(V i){Q o=vsw(i);o.p=float4(o.w.x/2560-1,1-o.w.z/2560,.5,1);return o;}
Texture2D holeT:register(t40); // where a vortex has opened the ground: below .5 there is no land
float4 phol(Q i):SV_Target{return saturate((t0.Sample(s0,i.a).a-misc.x/255)*2+.5);}
bool open_(float2 xz){return holeT.SampleLevel(sc,xz/5120,0).r<.5;}
float4 patl(Q i):SV_Target{if(key.x>.5)clip(min(min(i.a.x,i.a.y),1-max(i.a.x,i.a.y)));float4 c=t0.Sample(s0,i.a);return float4(c.rgb,c.a*i.d.a);}
float4 F_pter(TV i){float3 w=float3(i.w.x,i.w.y*topt.x,i.w.z);clip(w.y-.01);clip(open_(w.xz)?-1:1);float d=distance(i.w,cam.xyz);
 float mip=clamp(log2(max(length(fwidth(w.xz))/1.25,.6)),0,9);float e=1.25*exp2(max(mip,0));float2 g=float2(hgt(w.xz+float2(e,0),mip)-hgt(w.xz-float2(e,0),mip),hgt(w.xz+float2(0,e),mip)-hgt(w.xz-float2(0,e),mip))/(2*e);float3 N=normalize(float3(-g.x,1,-g.y));
 float shore=smoothstep(.01,.35,w.y);float3 S=sun.xyz;float3 L0=float3(1,1,1);
 // open sky seen from here: hollows are darker
 float occ=1;
 float3 light=L0*(Lsky.rgb*(.6+.4*N.y)*occ+SUNL*saturate(dot(N,S)));
 float3 al;float gloss=.1;float3 dn=N;float3 m=atlT.Sample(sc,w.xz/5120).rgb*.35+atlT.SampleBias(sc,w.xz/5120,4).rgb*.65;
 if(topt.y>0){al=.42;}
 else{float3 mac=lin(m);float lum=dot(mac,float3(.3,.59,.11));float mx=max(m.r,max(m.g,m.b)),mn=min(m.r,min(m.g,m.b)),sat=(mx-mn)/max(mx,.02);float green=saturate((m.g-max(m.r*.93,m.b))*9);
 float n1=fbm(w.xz/37),n2=fbm(w.xz/9+11);float2 u=w.xz+(n2-.45)*3;Ly a=mixl(ground(0,u/7.3),ground(1,u.yx/31),saturate(n1*1.8-.35));Ly far=ground(1,u/83);a.c=lerp(a.c,a.c*lerp(1,far.c,.6),saturate(d/250));
 float dry=1-green;float sand=saturate(smoothstep(.35,.75,dry+(n2-.45)*.5)*smoothstep(16,3,w.y)+smoothstep(2.6,1.2,w.y+n2));float steep=smoothstep(.80,.64,N.y+(n2-.45)*.16);float bare=saturate(dry*smoothstep(6,16,w.y)*.8);float snow=smoothstep(.55,.75,mn)*smoothstep(.25,.1,sat);
 float3 gx=ddx(w),gy=ddy(w);[branch]if(sand>0)a=mixl(a,gG(4,u/12,gx.xz/12,gy.xz/12),sand);float3 bw=pow(abs(N),4);bw/=bw.x+bw.z+1e-4;
 Ly k=(Ly)0;float2 kn=0;[branch]if(steep>0){float2 ax=float2(gx.z,-gx.y),ay=float2(gy.z,-gy.y),bx=float2(gx.x,-gx.y),by=float2(gy.x,-gy.y);Ly rx=gG(2,float2(w.z,-w.y)/37,ax/37,ay/37),rz=gG(2,float2(w.x,-w.y)/37,bx/37,by/37),fx=gG(3,float2(w.z,-w.y)/13,ax/13,ay/13),fz=gG(3,float2(w.x,-w.y)/13,bx/13,by/13);k.c=lerp(rx.c,rz.c,bw.z);k.h=lerp(rx.h,rz.h,bw.z);k.r=.8;k.n=float3(0,1,0);k.c*=lerp(1,dot(lerp(fx.c,fz.c,bw.z),.333),.65*exp(-d/220));k.c=lerp(k.c,1,.5*saturate(d/900));kn=lerp(rx.n.xz,rz.n.xz,bw.z)+.6*lerp(fx.n.xz,fz.n.xz,bw.z)*exp(-d/220);}
 float3 tx=normalize(cross(N,float3(0,1,.001))),ty=cross(tx,N);[branch]if(bare*(1-steep)>0)a=mixl(a,gG(1,u/19,gx.xz/19,gy.xz/19),bare*(1-steep));Ly o=mixl(a,k,steep);[branch]if(snow>0)o=mixl(o,gG(5,u/15,gx.xz/15,gy.xz/15),snow);float str=1/(1+d*.0025);dn=normalize(N+str*(1-steep)*float3(o.n.x,0,o.n.z)*.9+str*steep*(tx*kn.x+ty*kn.y));
 // new cliffs did not exist when the old colours were painted: give them rock colour
 mac=lerp(mac,float3(.105,.095,.080)*lerp(.8,1.25,n1),steep*.75);mac=lerp(mac,float3(.33,.27,.18),smoothstep(2.6,1.2,w.y+n2)*.7);
 float dl=dot(o.c,float3(.3,.59,.11));al=mac*lerp(dl.xxx,o.c,.45);al=lerp(al,dot(al,float3(.3,.59,.11)).xxx,.18);al*=lerp(.72,1.12,o.h)*1.35;float wet=smoothstep(1.1,.2,w.y+n2*.6);al*=lerp(1,.5,wet);gloss=lerp(1-o.r*.8,.8,wet);
 light=L0*(Lsky.rgb*(.6+.4*dn.y)*occ+SUNL*saturate(dot(dn,S)));}
 float3 col=al*light*1.25;float3 v=normalize(cam.xyz-i.w),h=normalize(v+S);gS=al*1.25*Lcol.rgb*saturate(dot(topt.y>0?N:dn,S));if(topt.y<=0)gS+=Lcol.rgb*pow(saturate(dot(dn,h)),lerp(12,90,gloss))*gloss*gloss*.18*saturate(dot(N,S)*4);
 if(topt.x<0){col*=.5;gS*=.5;}
 return float4(col,shore);}

// ---- HD models: vertex colours (stored as sqrt(c/2)), foliage cards when a texture is bound (t11)
cbuffer OC:register(b3){row_major float4x4 omat;float4 oa,ob,oc,own,owq[48];};  // oa: snow, time, scale, cut height; ob: glow rgb, burnt 0..1; oc.x: leaves burnt away
Texture2D leafT:register(t11);Texture2DArray matD:register(t12);Texture2DArray matN:register(t13);Texture2D skinN:register(t14);
// metres per repeat, same order as tools/models/mats.py
static const float matS[16]={1,1.6,1.6,2.2,2.4,.5,.35,.7,.8,1.2,1.3,3,2,2.4,1.5,1.6};
static const float matB[16]={0,1,1,1,.8,.7,.8,1,.5,.6,1.1,1.1,.5,.8,.9,1};
struct MV{float4 p:SV_Position;float3 w:TEXCOORD0;float3 n:NORMAL;float3 c:COLOR0;float3 uv:TEXCOORD1;nointerpolation float id:TEXCOORD2;float3 op:TEXCOORD3;float3 on:TEXCOORD4;};
cbuffer SK:register(b4){float4 bm[3*96];};
MV vskn(float3 p:POSITION,float4 n:NORMAL,float4 c:COLOR0,float2 uv:TEXCOORD0,uint4 bi:BLENDINDICES,float4 bw:BLENDWEIGHT){MV o;float4 a=0,b=0,d=0;[unroll]for(int k=0;k<4;k++){a+=bm[bi[k]*3]*bw[k];b+=bm[bi[k]*3+1]*bw[k];d+=bm[bi[k]*3+2]*bw[k];}
 float4 q=float4(p,1),w=float4(dot(a,q),dot(b,q),dot(d,q),1);o.id=round(c.a*255);o.op=p*oa.z;o.on=n.xyz;o.w=w.xyz;o.n=float3(dot(a.xyz,n.xyz),dot(b.xyz,n.xyz),dot(d.xyz,n.xyz));o.c=c.rgb*c.rgb*2;o.uv=float3(uv,c.a>.998);
 o.p=PRJ(w);return o;}
MV vmod(float3 p:POSITION,float4 n:NORMAL,float4 c:COLOR0,float2 uv:TEXCOORD0){MV o;float4 w=mul(omat,float4(p,1));float fol=c.a>.998;o.id=round(c.a*255);o.op=p*oa.z;o.on=n.xyz;
 w.xz+=fol*float2(sin(oa.y*1.3+w.x*.35+w.y*.6),cos(oa.y*1.1+w.z*.31+w.y*.5))*.012*max(p.y,0)*oa.z;
 o.w=w.xyz;o.n=mul((float3x3)omat,n.xyz);o.c=c.rgb*c.rgb*2;o.uv=float3(uv,fol);o.p=PRJ(w);return o;}
float h3(float3 p){p=frac(p*.1031);p+=dot(p,p.zyx+31.32);return frac((p.x+p.y)*p.z);}
float n3(float3 p){float3 i=floor(p),f=p-i;f=f*f*(3-2*f);return lerp(lerp(lerp(h3(i),h3(i+float3(1,0,0)),f.x),lerp(h3(i+float3(0,1,0)),h3(i+float3(1,1,0)),f.x),f.y),lerp(lerp(h3(i+float3(0,0,1)),h3(i+float3(1,0,1)),f.x),lerp(h3(i+float3(0,1,1)),h3(i+float3(1,1,1)),f.x),f.y),f.z);}
// night light behind doors and gable openings: own = count, colour; owq = centre+shape, half axes as 1/length
float3 lamps(MV i,float3 v){float3 p=i.op/max(oa.z,.01),g=0;int c=(int)own.x;[loop]for(int k=0;k<c;k++){float3 d=p-owq[k*3].xyz,U=owq[k*3+1].xyz,V=owq[k*3+2].xyz,N=normalize(cross(U,V));float x=dot(d,U),y=dot(d,V),z=abs(dot(d,N)),tri=owq[k*3].w;
  float f=smoothstep(.65,.25,z)*lerp(.35,1,abs(dot(normalize(i.on),N)));float wide=lerp(1,saturate(.5-.5*y)+.05,tri);float e=max(abs(x)/wide,abs(y));float core=smoothstep(1.02,.55,e)*(1-.3*tri),halo=exp(-max(length(float2(x/wide,y))-.7,0)*3.2)*.16;
  float fl=.88+.12*n3(float3(oa.y*2.3+k*7,owq[k*3].x*3,1));g+=(core*(.62+.38*saturate(.5-y*.5+.3*x))+halo)*f*fl;}
 return g*own.yzw*float3(1.55,.66,.17);}
float4 F_pmod(MV i){if(oa.w>-1e8)clip(oa.w-i.w.y+(n3(i.w*3)-.5)*.12);float heat=max(ob.r,max(ob.g,ob.b)),bn=0;
 if(ob.w>0||heat>0||oc.x>0)bn=n3(i.op*.75)*.62+n3(i.op*2.6)*.24+n3(i.op*11)*.14;bool fol=i.uv.z>.5;if(fol)clip(bn*.9+.08-max(oc.x*.95,ob.w*1.5)+(max(oc.x,ob.w)<=0));float3 v=normalize(cam.xyz-i.w),n=normalize(i.n),al=i.c;float gloss=0;
 if(fol){float2 sz;leafT.GetDimensions(sz.x,sz.y);float4 t=leafT.Sample(sw,i.uv.xy);float2 dx=ddx(i.uv.xy)*sz,dy=ddy(i.uv.xy)*sz;float lod=.5*log2(max(max(dot(dx,dx),dot(dy,dy)),1e-4));clip(t.a*(1+max(lod,0)*.22)-.42);al*=t.rgb;}
 else{if(dot(n,v)<0)n=-n;if(i.id>253.5){float4 t=leafT.Sample(sw,i.uv.xy);al*=t.rgb;gloss=t.a;float2 d=skinN.Sample(sw,i.uv.xy).xy*2-1; // characters: own colour and relief textures
   float3 px=ddx(i.w),py=ddy(i.w);float2 ux=ddx(i.uv.xy),uy=ddy(i.uv.xy);float3 a=cross(py,n),c=cross(n,px);float3 T=a*ux.x+c*uy.x,B=a*ux.y+c*uy.y;float mx=max(dot(T,T),dot(B,B));if(mx>1e-20){float r=rsqrt(mx);n=normalize(n+T*r*d.x+B*r*d.y);}}
  else if(i.id>.5){
  bool tri=i.id>100;int m=(int)(tri?i.id-100:i.id);float k=1/matS[m],b=matB[m];float4 t;float3 q;
  if(tri){float3 w=pow(abs(normalize(i.on)),6);w/=w.x+w.y+w.z;float2 a0=i.op.zy*k,a1=i.op.xz*k,a2=i.op.xy*k;a0.y=-a0.y;a2.y=-a2.y;
   t=matD.Sample(sw,float3(a0,m-1))*w.x+matD.Sample(sw,float3(a1,m-1))*w.y+matD.Sample(sw,float3(a2,m-1))*w.z;
   float2 n0=matN.Sample(sw,float3(a0,m-1)).xy*2-1,n1=matN.Sample(sw,float3(a1,m-1)).xy*2-1,n2=matN.Sample(sw,float3(a2,m-1)).xy*2-1;
   float3 d=float3(0,n0.y,n0.x)*w.x+float3(n1.x,0,-n1.y)*w.y+float3(n2.x,n2.y,0)*w.z;n=normalize(n+mul((float3x3)omat,d)/max(oa.z,.01)*b);}
  else{float2 uv=i.uv.xy*k;t=matD.Sample(sw,float3(uv,m-1));float2 d=(matN.Sample(sw,float3(uv,m-1)).xy*2-1)*b;
   float3 px=ddx(i.w),py=ddy(i.w);float2 ux=ddx(i.uv.xy),uy=ddy(i.uv.xy);float3 a=cross(py,n),c=cross(n,px);float3 T=a*ux.x+c*uy.x,B=a*ux.y+c*uy.y;float mx=max(dot(T,T),dot(B,B));if(mx>1e-14){float r=rsqrt(mx);n=normalize(n+T*r*d.x+B*r*d.y);}}
  al*=t.rgb*t.rgb*2.5*lerp(.72,1.12,t.a);}}
 float3 ember=0;if(ob.w>0){float e=ob.w*1.25-bn*.9-.02,b=smoothstep(-.03,.12,e);al=lerp(al*(1-.45*smoothstep(-.35,0,e)),float3(.022,.019,.017)*(1+1.6*n3(i.op*31)),b);ember=heat*float3(1.5,.30,.03)*exp(-e*e*1400)*(.35+.65*n3(i.op*9+float3(0,-oa.y*.6,0)));ember+=heat*float3(.9,.13,.01)*b*pow(n3(i.op*5+float3(0,-oa.y*.35,0)),5)*2;}
 if(topt.y>0)al=.42;float3 S=sun.xyz,L0=float3(1,1,1);float nl=dot(n,S);float d=fol?saturate(nl*.7+.3)*.9+saturate(dot(-v,S))*.25:saturate(nl);
 al=lerp(al,float3(.86,.89,.94),oa.x*smoothstep(.15,.6,n.y));
 float3 light=L0*(Lsky.rgb*(.62+.38*n.y)+SUNL*d);float3 col=al*light*1.25;float3 h=normalize(v+S);if(!fol)col+=LS*pow(saturate(dot(n,h)),18)*.02*saturate(nl*4);if(gloss>0)col+=LS*(pow(saturate(dot(n,h)),lerp(8,70,gloss))*gloss*gloss*.55*saturate(nl*4)+pow(1-saturate(dot(n,v)),4)*.05);
 if(own.x>0){float3 g=lamps(i,v);float lm=dot(al,float3(.3,.59,.11));col+=g*(.25+min(lm*3.2,1.1))*(1-ob.w);}
 float3 gl=al*lin(ob.rgb)*1.5;gl/=1+14*max(gl.r,max(gl.g,gl.b))*Lsky.w; // burning tint: eased where the night exposure would blow it out
 col+=ember+gl;return float4(col,tlight.a);}

// ---- grass blades (grass.cpp): 7 vertices per blade, 5 m tiles, thinner with distance
struct GV{float4 p:SV_Position;float3 c:COLOR0;float3 n:NORMAL;float3 w:TEXCOORD0;float t:TEXCOORD1;float2 f:TEXCOORD2;};
uint gh(uint x){x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;}
float gr(uint s,uint k){return gh(s+k*0x9E3779B9U)/4294967296.0;}
// size of one pixel at 1 m
float scr_px(){return 2*topt.z/max(length(float3(tclip[0].xyz)),.01);}
GV vgr(uint id:SV_VertexID,float4 t:NODE){GV o;o.p=float4(0,0,-1,1);o.c=0;o.n=float3(0,1,0);o.w=0;o.t=0;o.f=9;uint b=id/7,k=id%7;uint s=gh(uint(t.x)*73856093U^uint(t.y)*19349663U)+b*7919U;
 float2 xz=t.xy+float2(gr(s,1),gr(s,2))*t.z;float y=hgt(xz,0);float d=distance(float3(xz.x,y,xz.y),cam.xyz);float den=d<14?1:pow(14/d,1.6);float rank=(b+.5)/8192;float keep=saturate((den-rank)/(den*.25));float edge=1-smoothstep(t.w*.62,t.w*.97,d);keep*=edge;if(keep<=.02||y<1.2||open_(xz))return o;
 float3 m=atlT.SampleLevel(sc,xz/5120,1).rgb*.35+atlT.SampleLevel(sc,xz/5120,4.5).rgb*.65;float3 mc=atlT.SampleLevel(sc,xz/5120,.5).rgb;
 float green=saturate((m.g-max(m.r*.93,m.b))*9),gl=saturate((mc.g-max(mc.r*.95,mc.b))*9);
 float2 g=float2(hgt(xz+float2(1.25,0),0)-hgt(xz-float2(1.25,0),0),hgt(xz+float2(0,1.25),0)-hgt(xz-float2(0,1.25),0))/2.5;float3 N=normalize(float3(-g.x,1,-g.y));
 float patchy=vnoise(xz/2.3)*.6+vnoise(xz/.7+9)*.4,big=vnoise(xz/17+3);float cov=smoothstep(.10,.55,green*.55+gl*.45)*smoothstep(.76,.88,N.y)*smoothstep(1.6,3.2,y+patchy);
 if(gr(s,3)>cov*(.35+1.1*patchy))return o;
 float h=lerp(.14,.60,saturate(patchy*.9+big*.7-.35))*lerp(.65,1.25,gr(s,4))*(.35+.65*cov)*saturate(keep*1.5);float wd=.017*lerp(.7,1.5,gr(s,5))/pow(max(den,.01),.5);wd=max(wd,d*scr_px()*.55);
 bool fl=gr(s,6)<.012*smoothstep(.55,.8,vnoise(xz/6+40))&&d<45;
 float a=gr(s,7)*6.2832;float2 dir=float2(cos(a),sin(a));float3 vd=normalize(cam.xyz-float3(xz.x,y,xz.y));float2 side=normalize(lerp(float2(-dir.y,dir.x),normalize(float2(vd.z,-vd.x)+1e-4),.45)+1e-4);
 float v=k==6?1:(k/2)*.36;float tap=k==6?0:(1-v*v*.75);if(fl)h=max(h,.26)*1.15;float sg=(k&1)?.5:-.5;if(k==6)sg=0;
 float T=sun.w;float gust=vnoise(xz/14+T*float2(.55,.35))*1.1+sin(T*2.1+xz.x*.6+xz.y*.4+gr(s,8)*2)*.18;float2 wind=float2(.8,.55)*gust*.55;float2 bend=(dir*lerp(.15,.55,gr(s,9))+wind)*h*v*v;
 float3 P=float3(xz.x,y-.02,xz.y);P.xz+=side*sg*wd*tap+bend;P.y+=h*v*(1-.22*saturate(dot(bend,bend)/(h*h+1e-4)));
 // flower: the blade becomes one small quad that faces up and a little towards the viewer; petals are cut out in pgr
 if(fl){float2 q=float2(k&1?1:-1,k<4?-1:1);if(k==6)q=float2(1,1);float hs=max(.045,d*scr_px()*1.1)*lerp(.8,1.3,gr(s,12));float3 F=normalize(float3(0,1,0)+vd*.9),R=normalize(cross(F,float3(vd.z,.01,-vd.x))),U=cross(R,F);
  P=float3(xz.x,y+h*.92,xz.y);P.xz+=wind*h*.7;P+=(R*q.x+U*q.y)*hs;o.f=q;}
 float3 mac=lin(m);float lum=dot(mac,float3(.3,.59,.11));float3 al=lerp(mac,lum.xxx*float3(1,1,.8),.16)*1.15;float hu=gr(s,10);al*=lerp(float3(1.10,.98,.70),float3(.88,1.04,.92),hu)*lerp(.8,1.22,gr(s,11));
 float near=1-saturate((d-20)/50);al*=lerp(1,lerp(.52,1.34,v),lerp(.35,1,near));if(fl)al=(hu<.45?float3(.75,.72,.62):hu<.8?float3(.78,.55,.06):float3(.42,.22,.55))*.8;
 float3 bn=normalize(float3(dir.x,.6,dir.y));o.n=normalize(N+bn*.35*near);o.c=al;o.w=P;o.t=v;float4 q=float4(P,1);o.p=PRJ(q);return o;}
float4 F_pgr(GV i){float3 S=sun.xyz,L0=float3(1,1,1),al=topt.y>0?.42:i.c,n=normalize(i.n),v=normalize(cam.xyz-i.w);
 if(i.f.x<5){float q=length(i.f),a=atan2(i.f.y,i.f.x);clip((.62+.36*cos(a*5))-q);al=q<.28?float3(.62,.40,.04):al*lerp(.75,1.1,q);i.t=1;}
 float3 light=L0*(Lsky.rgb*(.6+.4*n.y)*lerp(.7,1,i.t)+0);gS=al*1.25*Lcol.rgb*(saturate(dot(n,S))+.22*i.t*saturate(dot(-v,S)));float3 col=al*light*1.25;return float4(col,1);}

// ---- the player's temple (citadel.cpp). ob.xyz = share of evil, neutral, good
Buffer<float4> cageT:register(t15);Texture2DArray citH:register(t16);Texture2DArray citC:register(t17);
struct CV{float4 p:SV_Position;float3 w:TEXCOORD0;float3 b:TEXCOORD1;float3 n:NORMAL;float2 uv:TEXCOORD2;nointerpolation float2 k:TEXCOORD3;float3 o:TEXCOORD4;float ao:TEXCOORD5;};
float citR(float2 uv,float k,float l){float a=citH.SampleLevel(sc,float3(uv,k),l).r,b=citH.SampleLevel(sc,float3(uv,k+10),l).r;return lerp(a,b,smoothstep(.15,.85,ob.x))*2-1.25;}
// cage: position+width, shared normal+height, own normal+scale, along, up. Parts sit on an anchor in the cell and are sized by the cell's scale
CV vcit(uint4 i:CAGE,float2 b:BLENDWEIGHT,float2 uv:TEXCOORD0,float4 off:OFFSET,float4 nn:NORMAL){CV o;float3 q=float3(b,1-b.x-b.y),P[3],N[3],T=0,M=0,U=0;float S=0;[unroll]for(int j=0;j<3;j++){uint a=i[j]*5;P[j]=cageT[a].xyz;N[j]=cageT[a+1].xyz;float4 m=cageT[a+2];M+=m.xyz*q[j];S+=m.w*q[j];T+=cageT[a+3].xyz*q[j];U+=cageT[a+4].xyz*q[j];}
 float3 p=P[0]*q.x+P[1]*q.y+P[2]*q.z,n=N[0]*q.x+N[1]*q.y+N[2]*q.z;n=normalize(n+float3(0,1e-5,0));o.k=float2(i.w&15,(i.w>>9)&1);o.ao=off.w;bool pol=(i.w>>8)&1;
 if(pol){ // the tower: follow the circle, not the 14 flat sides
  float3 r=float3(length(P[0].xz),length(P[1].xz),length(P[2].xz)),a=float3(atan2(P[0].z,P[0].x),atan2(P[1].z,P[1].x),atan2(P[2].z,P[2].x));float rf=r.x>.05?a.x:(r.y>.05?a.y:a.z);a=rf+(a-rf)-6.2831853*round((a-rf)/6.2831853);a=lerp(rf,a,step(.05,r));
  float3 g=q*step(.05,r);float th=dot(a,g)/max(g.x+g.y+g.z,1e-5),R=dot(r,q);p.xz=R*float2(cos(th),sin(th));}
 else if((i.w&15)!=8){float3 c=0;[unroll]for(int j=0;j<3;j++)c+=q[j]*(p-dot(p-P[j],N[j])*N[j]);p=lerp(p,c,.55);} // arms and garden walls: bend smoothly between the few original points
 if(i.w&512){float h=citR(uv,o.k.x,1)*clamp(S/3.4,.02,1.15);p+=n*h/max(oa.z,.01);o.n=mul((float3x3)omat,n);}
 else{M=normalize(M);T=normalize(T-M*dot(T,M));U=normalize(U-M*dot(U,M)-T*dot(U,T));if(i.w&1024){M=normalize(float3(M.x,0,M.z)+1e-5);U=float3(0,1,0);}
  uint md=(i.w>>4)&15;float m=md==0?1:md==1?smoothstep(.12,.9,ob.x):md==2?1-smoothstep(.1,.6,ob.x):md==3?smoothstep(.12,.9,ob.z):(ob.w>0?1:0);o.k.y=md==4?-1:o.k.y;float s=S*m;p+=T*off.x*s+U*off.y*s+M*(off.z*s-(m<.02?.3:0));o.n=mul((float3x3)omat,T*nn.x+U*nn.y+M*nn.z);}
 o.b=mul(omat,float4(p,1)).xyz;float4 w=mul(omat,float4(p,1));o.o=p*oa.z;o.w=w.xyz;o.uv=uv;
 o.p=PRJ(w);return o;}
float4 F_pcit(CV i){if(ob.w>0){float y=i.o.y;if(i.k.y<-.5)clip(min(ob.w+1.7-y,y-ob.w+11));else clip(ob.w+.25*sin(floor(i.o.x*.9)*2.3+floor(i.o.z*.9)*4.1)-y);}float3 v=normalize(cam.xyz-i.w),n=normalize(i.n);float k=i.k.x;float3 t=float3(i.uv,k);float4 e=citC.Sample(sc,t),u=citC.Sample(sc,t+float3(0,0,10)),g=citC.Sample(sc,t+float3(0,0,20));float4 c=e*ob.x+u*ob.y+g*ob.z;float glow=0;
 float3 dx=ddx(i.b),dy=ddy(i.b);if(k==8){clip(c.a-.45);n=normalize(cross(dy,dx));}
 else{if(k==9)glow=e.a*ob.x;if(i.k.y>.5){
  float2 ux=ddx(i.uv)*1024,uy=ddy(i.uv)*1024;float l=clamp(.5*log2(max(max(dot(ux,ux),dot(uy,uy)),1e-6)),0,9),s=exp2(max(l,0))/1024;float hu=citR(i.uv+float2(s,0),k,l)-citR(i.uv-float2(s,0),k,l),hv=citR(i.uv+float2(0,s),k,l)-citR(i.uv-float2(0,s),k,l);float2 gd=float2(hu,hv)/(2*s);float hx=dot(gd,ddx(i.uv)),hy=dot(gd,ddy(i.uv));
  float3 r1=cross(dy,n),r2=cross(n,dx);float det=dot(dx,r1);n=normalize(abs(det)*n-sign(det)*(hx*r1+hy*r2)+1e-12*n);}
  int m=ob.x>.5?10:2;float ks=1/matS[m+1];float3 w=pow(abs(normalize(i.n)),6);w/=w.x+w.y+w.z;float4 d=matD.Sample(sw,float3(i.o.zy*ks,m))*w.x+matD.Sample(sw,float3(i.o.xz*ks,m))*w.y+matD.Sample(sw,float3(i.o.xy*ks,m))*w.z;c.rgb*=lerp(1,d.rgb*d.rgb*2.5*lerp(.72,1.12,d.a),k==6?.12:.3);}
 if(dot(n,v)<-.2)n=-n;float3 al=(topt.y>0?.42:c.rgb)*i.ao,S=sun.xyz,L0=float3(1,1,1);float nl=saturate(dot(n,S));al=lerp(al,float3(.86,.89,.94),oa.x*smoothstep(.15,.6,n.y));
 float3 light=L0*(Lsky.rgb*(.62+.38*n.y)+SUNL*nl);float3 col=al*light*1.25;float3 h=normalize(v+S);col+=LS*pow(saturate(dot(n,h)),24)*.035*nl;col+=glow*float3(1.0,.26,.04)*(.35+.10*sin(oa.y*1.7+i.o.y*.4+i.o.x*.3))*(topt.y>0?0:1);
 return float4(col,1);}

// ---- creatures: a smooth surface computed from the game's blended and posed mesh (t15), fine sculpt and fur tied to it. ob: neutral, evil, good; oa: snow, time, scale
Buffer<float4> ctrP:register(t15);Texture2DArray ctrC:register(t16);Texture2DArray ctrH:register(t17);Texture2D ctrF:register(t18);Texture2DArray ctrO:register(t19);
struct RV{float4 p:SV_Position;float3 w:TEXCOORD0;float3 n:TEXCOORD1;float2 uv:TEXCOORD2;float4 h:TEXCOORD3;float3 t:TEXCOORD4;nointerpolation float4 k:TEXCOORD5;};
RV vctr(uint4 i:CAGE,float2 b:BLENDWEIGHT,float4 off:OFFSET0,float4 dsp:OFFSET1,float2 uv:TEXCOORD0,float4 ex:COLOR0){RV o;float3 q=float3(b,1-b.x-b.y),P0=ctrP[i.x*2].xyz,P1=ctrP[i.y*2].xyz,P2=ctrP[i.z*2].xyz,N=normalize(ctrP[i.x*2+1].xyz*q.x+ctrP[i.y*2+1].xyz*q.y+ctrP[i.z*2+1].xyz*q.z);
 float3 T=P1-P0;T=normalize(T-N*dot(T,N)+1e-7);float3 B=cross(N,T);bool f=i.w&1;float3 d=off.xyz;if(f&&(i.w&2))d*=saturate(1-1.6*ob.y);d.z+=dot(dsp.xyz,ob.xyz)*(f?0:1);
 float3 e=T*d.x+B*d.y;if(f){float a=off.w*off.w*length(d);e+=float3(sin(oa.y*1.9+P0.x*2+P0.y),0,cos(oa.y*1.6+P0.z*2))*a*.05;e.y-=a*.10;}
 float3 p=P0*q.x+P1*q.y+P2*q.z+(e+N*d.z)*oa.z;o.w=p;o.n=N;o.uv=uv;o.t=normalize(e+N*d.z+1e-6);o.h=float4(dsp.w,1-off.w,off.w,ex.x);o.k=float4(f,(i.w>>2)&3,ex.x,0);float4 w=float4(p,1);o.p=PRJ(w);return o;}
float ctrR(float2 uv,float t,float l){float n=floor(ob.w),h=0;h+=ctrH.SampleLevel(sc,float3(uv,t),l).r*ob.x;if(ob.y>.004)h+=ctrH.SampleLevel(sc,float3(uv,t+n),l).r*ob.y;if(ob.z>.004)h+=ctrH.SampleLevel(sc,float3(uv,t+2*n),l).r*ob.z;return h*2.4;}
float3 ctrA(float2 uv,float t){float n=floor(ob.w);float3 c=ctrC.Sample(sc,float3(uv,t)).rgb*ob.x;if(ob.y>.004)c+=ctrC.Sample(sc,float3(uv,t+n)).rgb*ob.y;if(ob.z>.004)c+=ctrC.Sample(sc,float3(uv,t+2*n)).rgb*ob.z;
 if(frac(ob.w)>.2){float4 m=ctrO.Sample(sc,float3(uv,t));c=lerp(c,m.rgb,smoothstep(.12,.6,m.a));}return c;} // tattoos, bruises, cuts
float3 ctrOut(float3 col,float3 w){return col;}
float4 F_pctr(RV i){float3 v=normalize(cam.xyz-i.w),n=normalize(i.n),S=sun.xyz,L0=float3(1,1,1);float t=i.k.y;float3 al=ctrA(i.uv,t);float3 col=0;
 if(i.k.x>.5){float2 sz;ctrF.GetDimensions(sz.x,sz.y);float4 f=ctrF.Sample(sw,i.h.xy);float2 dx=ddx(i.h.xy)*sz,dy=ddy(i.h.xy)*sz;float l=.5*log2(max(max(dot(dx,dx),dot(dy,dy)),1e-4));clip(f.a*(1+max(l,0)*.25)-.40);
  float3 T=normalize(i.t);al*=(.50+.85*f.r)*lerp(.50,1.18,smoothstep(0,.75,i.h.z))*(.86+.28*i.k.z);float nl=saturate(dot(n,S)*.75+.25),ts=dot(T,S),k=sqrt(saturate(1-ts*ts));al=lerp(al,float3(.86,.89,.94),oa.x*smoothstep(.2,.7,n.y));
  col=al*L0*1.25*(Lsky.rgb*(.62+.38*n.y)+SUNL*nl*lerp(.72,1,k));float3 h=normalize(v+S);float th=dot(T,h);col+=LS*sqrt(max(al,0))*pow(sqrt(saturate(1-th*th)),60)*.10*nl*i.h.z;float rim=pow(1-saturate(dot(n,v)),3);col+=al*L0*Lsky.rgb*rim*.7*saturate(.4+dot(S,-v));}
 else{float2 ux=ddx(i.uv)*2048,uy=ddy(i.uv)*2048;float l=clamp(.5*log2(max(max(dot(ux,ux),dot(uy,uy)),1e-6)),0,9),s=exp2(l)/2048;float hu=ctrR(i.uv+float2(s,0),t,l)-ctrR(i.uv-float2(s,0),t,l),hv=ctrR(i.uv+float2(0,s),t,l)-ctrR(i.uv-float2(0,s),t,l);float2 g=float2(hu,hv)/(2*s)*oa.z;float hx=dot(g,ddx(i.uv)),hy=dot(g,ddy(i.uv));
  float3 dx=ddx(i.w),dy=ddy(i.w);dx-=n*dot(dx,n);dy-=n*dot(dy,n);float3 r1=cross(dy,n),r2=cross(n,dx);float det=dot(dx,r1);float3 m=normalize(abs(det)*n-sign(det)*(hx*r1+hy*r2)+1e-14*n);
  float w=dot(m,S);float3 nl=saturate((w+float3(.28,.14,.09))/(1+float3(.28,.14,.09)));al=lerp(al,float3(.86,.89,.94),oa.x*smoothstep(.2,.7,n.y));
  col=al*L0*1.25*(Lsky.rgb*(.62+.38*m.y)+SUNL*nl);float3 h=normalize(v+S);col+=LS*(pow(saturate(dot(m,h)),22)*.06+pow(saturate(dot(m,h)),70)*.05)*saturate(w*3)+al*L0*Lsky.rgb*2*pow(1-saturate(dot(m,v)),4)*.25;}
 return float4(ctrOut(col,i.w),1);}
struct EV{float4 p:SV_Position;float3 l:TEXCOORD0;float3 w:TEXCOORD1;float3 n:TEXCOORD2;};
EV veye(float3 q:POSITION){EV o;bool lid=oa.z>1.5;float3 d=q;if(lid&&q.y<0){q.y*=.02;}float bul=lid?0:.13*smoothstep(.80,.97,-d.z);float3 p=q*(lid?2.30:2.0)*(1+bul);o.l=d;float4 w=mul(omat,float4(p,1));o.w=w.xyz;o.n=mul((float3x3)omat,lid?q:d);o.p=PRJ(w);return o;}
float eyeN(float2 p){return frac(sin(dot(floor(p),float2(127.1,311.7)))*43758.5453);}
float eyeV(float2 p){float2 f=frac(p);f=f*f*(3-2*f);return lerp(lerp(eyeN(p),eyeN(p+float2(1,0)),f.x),lerp(eyeN(p+float2(0,1)),eyeN(p+1),f.x),f.y);}
// ---- creatures with a mesh of their own. ctrP: bone rows for three moods, then body shapes, bone count, palette. ob: neutral, evil, good, marks
struct C4{float4 p:SV_Position;float3 w:TEXCOORD0;float3 n:TEXCOORD1;float4 uv:TEXCOORD2;float4 h:TEXCOORD3;float3 t:TEXCOORD4;nointerpolation uint2 k:TEXCOORD5;};
// written out without loops: Microsoft's compiler turns the looped version into torn meshes
void bone4(uint r,float g,float3 v,float3 m,inout float3 q,inout float3 n){if(g>=.0004){float4 A=ctrP[r],B=ctrP[r+1],C=ctrP[r+2];q+=g*float3(dot(A,float4(v,1)),dot(B,float4(v,1)),dot(C,float4(v,1)));n+=g*float3(dot(A.xyz,m),dot(B.xyz,m),dot(C.xyz,m));}}
void mood4(uint o,float a,float3 v,float3 m,uint4 bi,float4 bw,inout float3 q,inout float3 n){if(a>=.002){o+=32;bone4(o+bi.x*3,a*bw.x,v,m,q,n);bone4(o+bi.y*3,a*bw.y,v,m,q,n);bone4(o+bi.z*3,a*bw.z,v,m,q,n);bone4(o+bi.w*3,a*bw.w,v,m,q,n);}}
C4 vct4(float4 p0:POSITION0,float4 p1:POSITION1,float4 p2:POSITION2,float4 n0:NORMAL0,float4 n1:NORMAL1,float4 n2:NORMAL2,float4 d0:DELTA0,float4 d1:DELTA1,float4 d2:DELTA2,float4 d3:DELTA3,uint4 bi:BLENDINDICES,float4 bw:BLENDWEIGHT,float2 uv:TEXCOORD0,float2 u2:TEXCOORD1,uint4 x:COLOR0,uint id:SV_VertexID){C4 o;
 float4 sh=ctrP[30];uint nb=uint(ctrP[31].x+.5);
 float3 de=x.x==2?0:((d0.xyz*2-1)*sh.x+(d1.xyz*2-1)*sh.y+(d2.xyz*2-1)*sh.z+(d3.xyz*2-1)*sh.w)*12;float3 q=0,n=0;
 mood4(0,ob.x,p0.xyz*100+de/max(ob.x,.25)*min(1,ob.x*4),n0.xyz,bi,bw,q,n);mood4(nb*3,ob.y,p1.xyz*100,n1.xyz,bi,bw,q,n);mood4(nb*6,ob.z,p2.xyz*100,n2.xyz,bi,bw,q,n);
 float t=x.y/255.;if(x.x==1){float g=t*t*oa.z*.10;q+=float3(sin(oa.y*1.9+q.x*.7+q.y),0,cos(oa.y*1.6+q.z*.7))*g;}
 o.w=q;o.n=normalize(n+1e-9);o.uv=float4(uv,u2);o.k=uint2(x.x,x.w);o.t=d0.xyz*2-1;uint lk=(x.z>>1)&3;o.h=float4((lk+(x.z&1))*.25,1-t,t,(x.z>>1)/127.);
 float4 w=float4(q,1);o.p=PRJ(w);return o;}
float3 pal4(uint t){uint r=t*3;return ctrP[r].rgb*ob.x+ctrP[r+1].rgb*ob.y+ctrP[r+2].rgb*ob.z;}
float palw(uint t){uint r=t*3;return ctrP[r].a*ob.x+ctrP[r+1].a*ob.y+ctrP[r+2].a*ob.z;}
float4 ct4A(float4 uv,uint l){float4 c=ctrC.Sample(sc,float3(uv.xy,0))*ob.x;if(ob.y>.004)c+=ctrC.Sample(sc,float3(uv.xy,1))*ob.y;if(ob.z>.004)c+=ctrC.Sample(sc,float3(uv.xy,2))*ob.z;if(ob.w>.5){float4 m=ctrO.Sample(sc,float3(uv.zw,l));c.rgb=lerp(c.rgb,m.rgb,smoothstep(.12,.6,m.a));}return c;}
#define SKY4(m) (Lsky.rgb*(.62+.38*(m).y))
static float gP=0;
#define SUN4 (gP>.5?float3(1,.93,.80)*.95:SUNL)
#define AMB(m) (adv?float3(.40,.41,.44)*(.66+.34*(m).y):SKY4(m))
float terSh(float3 w);float casSh(float3 w,float3 n,float2 px);float cloudSh(float3 w);
float4 F_pct4(C4 i){float3 v=normalize(cam.xyz-i.w),n=normalize(i.n),S=sun.xyz,L0=float3(1,1,1),h=normalize(v+S),col=0;uint ty=i.k.x;bool adv=ctrP[31].z>.5;if(oa.w>.004){uint2 q=uint2(i.p.xy)&3;float m[16]={0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5};if(oa.w>(m[q.y*4+q.x]+.5)/16)discard;} // advisors fade in and out
 float wr=1;bool bk=false;if(ctrP[31].w>.5&&ty==0){bk=ob.w>.5;wr=1-i.h.z;wr*=wr*(3-2*wr);if(wr<.01)discard;} // the player's wrist fades away
 float hs=1;if(ctrP[31].w>.5&&Lmode.x>.5&&Lmode.x<1.5){hs=terSh(i.w)*casSh(i.w+Ldir.xyz*(ctrP[31].w-1),n,i.p.xy)*cloudSh(i.w);gD=hs;} // drawn after the shadow step, so it looks its own shadow up, starting beyond itself: its place in the shadow map is one frame old
 if(adv){float3 rt=normalize(cross(float3(0,1,0),v));S=normalize(v*.62+float3(0,.62,0)+rt*.48);L0=float3(1,1,1)*Lmisc.y*1.15;gP=1;h=normalize(v+S);} // portrait light that travels with the camera, as in the original

 if(bk){float3 m=normalize(v+float3(0,.5,0)-n*.55);float3 tx=ct4A(i.uv,i.k.y).rgb;col=lerp(pal4(1),tx,.65)*lerp(.62,1,saturate(i.h.z*2.2))*L0*1.25*(AMB(m)+SUN4*saturate(dot(m,S)*.6+.2));}
 else if(ty==1){float2 sz;ctrF.GetDimensions(sz.x,sz.y);float4 f=ctrF.Sample(sw,i.h.xy);float2 dx=ddx(i.h.xy)*sz,dy=ddy(i.h.xy)*sz;float l=.5*log2(max(max(dot(dx,dx),dot(dy,dy)),1e-4));clip(f.a*(1+max(l,0)*.25)-.40);
  float3 al=adv?i.t*i.t:ct4A(i.uv,i.k.y).rgb;float3 wx=ddx(i.w),wy=ddy(i.w);float2 gx=float2(ddx(i.h.y),ddy(i.h.y));float3 T=normalize(-(wx*gx.x+wy*gx.y)+1e-6*n);T=normalize(T-n*dot(T,n)*.6+1e-6);
  al*=adv?(.55+.72*f.r)*lerp(.62,1.08,smoothstep(0,.30,i.h.z))*(.80+.34*i.h.w):lerp((.46+.86*f.r)*lerp(.34,1.10,smoothstep(0,.75,i.h.z))*(.72+.46*i.h.w),lerp(.78,.92,i.h.z)*(.88+.14*i.h.w),smoothstep(.6,3.2,l));al=lerp(al,float3(.86,.89,.94),oa.x*smoothstep(.2,.7,n.y));float nl=saturate(dot(n,S)*.86+.14),ts=dot(T,S),k=sqrt(saturate(1-ts*ts));
  col=al*L0*1.25*(AMB(n)+SUN4*nl*lerp(.75,1,k));float th=dot(T,h);col+=(gP>.5?L0:LS)*sqrt(max(al,0))*pow(sqrt(saturate(1-th*th)),50)*.045*nl*i.h.z;col+=al*L0*Lsky.rgb*2*pow(1-saturate(dot(n,v)),3)*.12*saturate(.4+dot(S,-v));}
 else if(ty==2){float3 l=normalize(i.t);if(dot(n,v)<0)n=-n;float a=acos(clamp(l.z,-1,1)),t=atan2(l.y,l.x),ev=ob.y,R=adv?palw(1):.86,sl=palw(9),p=palw(2);float d=lerp(a,sqrt(l.x*l.x*4.6+l.y*l.y*.8),sl);float3 c1=pal4(2),c2=pal4(9);float x=saturate(a/R),fib=eyeV(float2(t*22,a*7))*.6+eyeV(float2(t*51,a*13))*.4;
  float3 ic=lerp(c2,c1,saturate(smoothstep(.95,.45,x)+(fib-.5)*.9))*(.65+.7*fib);ic*=1-.9*smoothstep(.78,1.,x);float vn=adv?pow(1-abs(eyeV(float2(t*7,a*5))-eyeV(float2(t*7+9,a*7+3))),22)*smoothstep(R,1.3,a):0;float3 al=lerp(ic,adv?pal4(1)*lerp(float3(1,1,1),float3(.86,.38,.30),saturate(.6*vn+.25*smoothstep(.9,1.5,a))):float3(.105,.052,.037),smoothstep(R-.02,R+.05,a));al*=smoothstep(p-.02,p+.03,d)*.985+.015;float shd=lerp(.40,1,smoothstep(.85,.05,l.y));float nl=saturate(dot(n,S)*.85+.15);col=al*shd*L0*1.35*((gP>.5?float3(.40,.46,.54):Lsky.rgb*1.2)+SUN4*nl);
  float3 r=reflect(-v,n);col+=(gP>.5?L0:LS)*(pow(saturate(dot(n,h)),520)*1.3+pow(saturate(dot(n,h)),60)*.05);col+=lerp(float3(.10,.10,.08),float3(.42,.50,.62),smoothstep(-.1,.5,r.y))*(gP>.5?L0:L0*Lsky.rgb*2)*(.03+.35*pow(1-saturate(dot(n,v)),4))*shd;col+=c1*ev*.28*step(p,d)*smoothstep(R,p,a);
  float ld=saturate(ctrP[31].y);if(ld>.01){float e=lerp(1.02,-.50,ld),u=l.y-e+l.x*l.x*.22,lo=-1.02+.52*ld-l.y-l.x*l.x*.2;float m=max(u,lo),aa=max(fwidth(m),.004);float cov=smoothstep(-aa,aa,m);float3 sk=pal4(1)*.85*(.82+.18*sin(l.y*34+l.x*3));sk*=lerp(.12,1,smoothstep(.0,.16,m));float nl2=saturate(dot(n,S)*.8+.2);col=lerp(col,sk*L0*1.25*(AMB(n)+SUN4*nl2),cov);}}
 else if(ty){float3 al=pal4(ty);float ro=palw(ty);if(ty==3)al*=lerp(.70,1.06,i.h.z);if(dot(n,v)<0)n=-n;float w=dot(n,S);float3 nl=saturate((w+float3(.35,.18,.14))/(1+float3(.35,.18,.14)));float in_=ty>=3&&ty<=5?.62:1;col=al*in_*L0*1.25*(AMB(n)+SUN4*nl);col+=(gP>.5?L0:LS)*pow(saturate(dot(n,h)),lerp(140,12,ro))*lerp(.38,.04,ro)*saturate(w*3)*in_;}
 else{float4 a=ct4A(i.uv,i.k.y);float3 al=a.rgb;float br=smoothstep(.62,.88,a.a);al*=adv?1:lerp(.62,1,br);if(adv)br=saturate(a.a*2-1);float2 g=ctrH.Sample(sc,float3(i.uv.xy,0)).rg*ob.x;if(ob.y>.004)g+=ctrH.Sample(sc,float3(i.uv.xy,1)).rg*ob.y;if(ob.z>.004)g+=ctrH.Sample(sc,float3(i.uv.xy,2)).rg*ob.z;
  float3 wx=ddx(i.w),wy=ddy(i.w);float2 ux=ddx(i.uv.xy),uy=ddy(i.uv.xy);float de=ux.x*uy.y-ux.y*uy.x;float3 T=(wx*uy.y-wy*ux.y)*sign(de),B=(wy*ux.x-wx*uy.x)*sign(de);T=normalize(T-n*dot(T,n)+1e-9);B=B-n*dot(B,n);B=normalize(B-T*dot(B,T)+1e-9);float3 m=normalize(T*g.x+B*g.y+n*sqrt(saturate(1-dot(g,g))));
  float w=dot(m,S);float3 nl=saturate((w+float3(.28,.14,.09))/(1+float3(.28,.14,.09)));al=lerp(al,float3(.86,.89,.94),oa.x*smoothstep(.2,.7,n.y));col=al*L0*1.25*(AMB(m)+SUN4*nl);col+=(gP>.5?L0:LS)*(pow(saturate(dot(m,h)),22)*.06+pow(saturate(dot(m,h)),90)*.22*br)*saturate(w*3);}
 if(ctrP[31].w>.5)col*=lerp(.42,.55,hs);return float4(ctrOut(col,i.w),wr);}
float4 F_peye(EV i){float3 l=normalize(i.l),n=normalize(i.n),v=normalize(cam.xyz-i.w),S=sun.xyz,L0=float3(1,1,1);if(dot(n,v)<0)n=-n;float ev=ob.y,gd=ob.z;
 if(oa.z>1.5){float cr=sin(l.y*46+eyeV(l.xz*6)*2)*.5+.5;float3 al=float3(.86,.80,.78)*(.80+.20*cr)*(.86+.14*eyeV(l.xz*40));al*=lerp(.35,1,smoothstep(.02,.16,l.y));float nl=saturate(dot(n,S)*.8+.2);return float4(ctrOut(al*L0*(Lsky.rgb*1.25*(.6+.4*n.y)+SUNL*nl),i.w),1);}
 float a=acos(clamp(-l.z,-1,1)),t=atan2(l.y,l.x);float R=.56,P=lerp(.235,.10,ev);float3 iris=lerp(lerp(float3(.22,.085,.022),float3(.50,.035,.012),ev),float3(.07,.20,.46),gd);
 float fib=eyeV(float2(t*26,a*9))*.6+eyeV(float2(t*58,a*16))*.4;float3 ic=iris*(.45+1.25*fib)*lerp(.55,1.35,smoothstep(P,R*.92,a));ic+=iris*1.2*exp(-pow((a-P-.07)/.045,2));ic*=1-.88*smoothstep(R-.10,R,a);
 float vein=pow(1-abs(eyeV(float2(t*7,a*5))-eyeV(float2(t*7+9,a*7+3))),22);float3 sw_=lerp(float3(.56,.50,.44),float3(.62,.34,.10),ev*.8);sw_=lerp(sw_,float3(.75,.76,.77),gd);sw_*=lerp(float3(1,1,1),float3(.95,.42,.34),saturate(vein*.55*smoothstep(R,1.3,a)+.25*smoothstep(.95,1.5,a)));sw_*=1-.45*smoothstep(.85,1.45,a);
 float3 al=lerp(ic,sw_,smoothstep(R-.02,R+.035,a));al*=smoothstep(P-.02,P+.025,a)*.985+.015;float sh=lerp(.42,1,smoothstep(.75,-.05,l.y));
 float nl=saturate(dot(n,S)*.85+.15);float3 col=al*sh*L0*1.2*(Lsky.rgb*1.2+SUNL*nl);float3 h=normalize(v+S),r=reflect(-v,n);float cor=smoothstep(.78,.62,a);
 col+=LS*(pow(saturate(dot(n,h)),420)*2.2+pow(saturate(dot(n,h)),60)*.05);col+=lerp(float3(.10,.10,.08),float3(.42,.50,.62),smoothstep(-.1,.5,r.y))*Lsky.rgb*2*(.03+.35*pow(1-saturate(dot(n,v)),4))*lerp(.5,1.2,cor)*sh;col+=iris*ev*.9*smoothstep(R,P,a)*step(P,a);
 return float4(ctrOut(col,i.w),1);}
