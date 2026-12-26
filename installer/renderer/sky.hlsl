// ---- sky, clouds, weather (sky.cpp). Lwx: cloud cover, haze, mist, wet. Lmode: y frame, z darkness of storms and evil, w moon phase
Texture2D lutT:register(t28);Texture3D noiT:register(t29);Texture2D<float> cshT:register(t30);Texture2D cldT:register(t31);Texture2D domT:register(t32);Texture2D fogT:register(t33);
static const float CB=1500,CH=1300; // cloud base above the sea (or the camera), thickness
float cbase(){return CB+max(0,Lcam.y-700);}
float2 llOf(float3 r){return float2(atan2(r.z,r.x)/6.2831853+.5,clamp(sqrt(asin(saturate(abs(r.y)))/1.5707963),.5/128,1-.5/128));}
float3 dirOf(float2 u){float a=(u.x-.5)*6.2831853,e=u.y*u.y*1.5707963;return float3(cos(a)*cos(e),sin(e),sin(a)*cos(e));}
float3 skyOf(float3 r){return lutT.SampleLevel(fW,llOf(r),0).rgb;}
float hg(float c,float g){float q=1+g*g-2*g*c;return (1-g*g)/(12.566*q*sqrt(q));}
float evl(){return saturate(Lgnd.w-1);}
// light scattered by air and haze towards us from one lamp in the sky
float3 scat(float3 r,float3 S,float3 E){const float R=6360e3;const float3 bR=float3(5.8,13.5,33.1)*1e-6,bO=float3(.65,1.88,.085)*1e-6;float ev=evl();float hz=Lwx.y+ev*3;float bM=3.2e-6*hz;float3 aM=lerp(float3(1,1.12,1.36),float3(.75,1.35,2.1),ev);
 float mu=dot(r,S),pR=.0597*(1+mu*mu),pM=lerp(hg(mu,.76),hg(mu,.2),.25);float y=max(r.y,0);float L=-R*y+sqrt(R*R*y*y+2*R*60e3);L=min(L,420e3);float3 od=0,o=0;float pt=0;
 [loop]for(int i=0;i<22;i++){float t=(i+1)/22.;t=t*t*L;float tm=(t+pt)*.5,dt=t-pt;pt=t;float3 P=float3(0,R,0)+r*tm;float l=length(P),h=l-R;float dR=exp(-h/8000),dM=exp(-h/1200);float3 k=bR*dR+bM*aM*dM+bO*saturate(1-abs(h-25e3)/15e3);od+=k*dt;
  float c=dot(P/l,S)+sqrt(max(2*h,0)/R);float m=1/(max(c,0)+.15*pow(max(93.885-degrees(acos(clamp(c,0,1))),.5),-1.253));float vis=smoothstep(-.012,.02,c);float3 sd=(bR*8000*dR+bM*aM*1200*dM+bO*15e3)*m;float3 T=exp(-sd)*vis,V=exp(-od);
  o+=V*dt*(T*(bR*dR*pR+bM*dM*pM)+(pow(T,.35)*vis*.026)*(bR*dR+bM*dM*.8*lerp(1,float3(.9,.7,.5),ev)));}
 return o*E;}
float4 plut(FV i):SV_Target{float3 r=dirOf(i.u);float3 o=scat(r,Lsun3.xyz,float3(30,29,28));o+=scat(r,Lmoon3.xyz,float3(.34,.42,.60)*Lcol.w*smoothstep(-.05,.15,Lmoon3.y));o+=float3(.0035,.0052,.0105)*(1+1.2*(1-r.y));
 float cv=smoothstep(.55,.95,Lwx.x);float g=dot(o,float3(.25,.6,.15));o=lerp(o,g*lerp(float3(.92,.98,1.08),float3(1.0,.86,.74),evl()),cv*.65)*(1-.45*Lmode.z);o+=Lwind.w*float3(.35,.40,.55);return float4(o,1);}
// ---- noise blocks that repeat: r billowy shape, g fine detail
float3 hh(float3 p,float n){p=p-n*floor(p/n);p=frac(p*float3(.1031,.1030,.0973)+.013);p+=dot(p,p.yxz+33.33);return frac((p.xxy+p.yxx)*p.zyx);}
float wor(float3 p,float n){p*=n;float3 c=floor(p),f=p-c;float d=9;[loop]for(int z=-1;z<=1;z++)[loop]for(int y=-1;y<=1;y++)[loop]for(int x=-1;x<=1;x++){float3 o=float3(x,y,z);float3 q=o+hh(c+o,n)-f;d=min(d,dot(q,q));}return 1-saturate(sqrt(d));}
float per(float3 p,float n){p*=n;float3 c=floor(p),f=p-c;float3 w=f*f*f*(f*(f*6-15)+10);float v[8];[unroll]for(int k=0;k<8;k++){float3 o=float3(k&1,(k>>1)&1,k>>2);v[k]=dot(hh(c+o,n)*2-1,f-o);}return lerp(lerp(lerp(v[0],v[1],w.x),lerp(v[2],v[3],w.x),w.y),lerp(lerp(v[4],v[5],w.x),lerp(v[6],v[7],w.x),w.y),w.z);}
float4 pnoi(FV i):SV_Target{float3 p=float3(i.u,(Lmode.y+.5)/128);float a=0,k=.5;[loop]for(int o=0;o<5;o++){a+=per(p,4*exp2(o))*k;k*=.5;}a=saturate(a*1.15+.5);float w=wor(p,4)*.6+wor(p,8)*.27+wor(p,16)*.13;float s=saturate((a-(w*-1+1)*.0)*1);s=saturate(w+(1-w)*(a-.35)*1.1);
 float d=wor(p,10)*.6+wor(p,20)*.28+wor(p,40)*.12;return float4(s,d,a,1);}
float cden(float3 p,bool fine){float h=(p.y-cbase())/CH;if(h<=0||h>=1)return 0;p.xz+=Lwind.xy;float big=noiT.SampleLevel(fW,float3(p.xz/42000,.37),0).b*.6+noiT.SampleLevel(fW,float3(p.zx/15000,.71),0).b*.4;
 float cov=saturate(Lwx.x+(big-.5)*2.2*(1-abs(Lwx.x*2-1)*.55));if(cov<=.02)return 0;float top=lerp(.35,1,saturate(cov*1.2));float g=smoothstep(0,.10,h)*smoothstep(top,top*.35,h);
 float s=noiT.SampleLevel(fW,p*float3(1,1.15,1)/6400,0).r;float d=saturate((s*g-(1-cov*.82))/max(cov*.82,.05));if(d<=0)return 0;
 if(fine){float e=noiT.SampleLevel(fW,(p+float3(Lwind.z*3,0,0))/1150,0).g;d=saturate((d-(1-e)*.38*(1-d*.7))/(1-.2));}return d;}
float4 clouds(float3 o,float3 r,int N,float jit,bool fine){float y=r.y;if(y<.012)return float4(0,0,0,1);float b=cbase();float t0=(b-o.y)/y,t1=(b+CH-o.y)/y;t1=min(t1,t0+9000);float T=1;float3 C=0;float dt=(t1-t0)/N;float mu=dot(r,Ldir.xyz);float ev=evl(),dk=Lmode.z;
 float ph=max(hg(mu,.72)*.75,hg(mu,-.18)*.9)+.035;float3 sun=Lcol.rgb*12.566*lerp(1,float3(.82,.62,.48),ev)*(1-.55*dk)*(1-.62*Lcol.w);float3 amb=Lsky.rgb*lerp(1,float3(.62,.52,.46),ev)*(1-.5*dk)+Lwind.w*float3(2.2,2.4,3);float D=0;
 [loop]for(int i=0;i<N;i++){float t=t0+(i+jit)*dt;float3 p=o+r*t;float d=cden(p,fine);if(d>.002){float h=(p.y-b)/CH;float s=0,q=70;[loop]for(int k=0;k<5;k++){p+=Ldir.xyz*q;s+=cden(p,false)*q;q*=1.7;}
   float od=s*.020;float3 L=sun*ph*(exp(-od)*.75+exp(-od*.22)*.30)*(1-.55*exp(-d*22*.35-.15))+amb*(.42+.75*h);float a=exp(-d*.024*min(dt,160));if(D==0)D=t;C+=T*(1-a)*L;T*=a;if(T<.015){T=0;break;}}}
 float f=exp(-t0/lerp(26000,11000,saturate((Lwx.y-1)/4)));float3 bg=skyOf(r);C=lerp(bg*(1-T),C,f);return float4(C,T);}
float4 pcld(FV i):SV_Target{float3 r=rayOf(i.u);float4 c=clouds(Lcam.xyz,r,44,frac(ign(i.p.xy)+Lmode.y*.618034),true);
 // follow the picture of the last frames to smooth the grain
 float3 X=float3(Lprev[0].x,Lprev[1].x,Lprev[2].x),Y=float3(Lprev[0].y,Lprev[1].y,Lprev[2].y),Z=float3(Lprev[0].z,Lprev[1].z,Lprev[2].z);float z=dot(r,Z)/dot(Z,Z);float2 q=float2(dot(r,X)/dot(X,X),dot(r,Y)/dot(Y,Y))/max(z,1e-4);float2 u=q*float2(.5,-.5)+.5;
 if(z>0&&all(u>.002)&&all(u<.998)&&Lprev[3].w>.5){float4 h=fT0.SampleLevel(fL,u,0);c=lerp(h,c,.10);}return c;}
float4 pdom(FV i):SV_Target{float3 r=dirOf(i.u);return clouds(float3(Lcam.x,0,Lcam.z),r,22,.5,false);}
float4 pcsh(FV i):SV_Target{float3 w=float3(i.u.x*10240-2560,0,i.u.y*10240-2560);float3 S=Ldir.xyz;S.y=max(S.y,.12);S=normalize(S);float b=cbase(),s=0;[loop]for(int k=0;k<8;k++){float3 p=w+S*((b+CH*(k+.5)/8)/S.y);s+=cden(p,false);}return exp(-s*CH/8*.011/lerp(1,S.y,.5));}
float cloudSh(float3 w){float3 S=Ldir.xyz;S.y=max(S.y,.12);float2 p=w.xz-S.xz/S.y*w.y;return lerp(1,cshT.SampleLevel(fL,(p+2560)/10240,0),.70);}
// ---- the picture behind everything
float3 h3v(float3 p){p=frac(p*float3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return frac((p.xxy+p.yxx)*p.zyx);}
float3 stars(float3 r){float a=Lwind.z*.0004+Lsun3.x*.6;r=float3(r.x*cos(a)-r.z*sin(a),r.y,r.x*sin(a)+r.z*cos(a));float3 o=0;[loop]for(int k=0;k<2;k++){float n=k?260:150;float3 p=r*n,c=floor(p);float3 h=h3v(c+k*31);if(h.x>(k?.955:.975)){float3 q=normalize(c+.3+.4*h3v(c+9.1));float d=length(r-q)*n;float m=pow(h3v(c+4.7).y,9)*2.6+.07;float tw=.8+.2*sin(Lwind.z*(3+5*h.y)+h.z*40);o+=m*tw*exp(-d*d*(k?16:34))*lerp(float3(1,.8,.62),float3(.72,.84,1.2),h.z);}}
 float b=dot(r,normalize(float3(.45,.42,.79)));float n=n3(r*5)*.5+n3(r*13)*.3+n3(r*31)*.2;o+=float3(.55,.62,.85)*exp(-b*b*22)*pow(saturate(n*1.35-.18),2.2)*.055;return o*.55;}
float4 pskd(FV i):SV_Target{float3 r=rayOf(i.u);bool up=r.y>=0;float3 m=up?r:float3(r.x,-r.y,r.z);float3 c=skyOf(m);float n=Lcol.w;if(n>.01)c+=stars(m)*n*smoothstep(0,.18,m.y);
 {float3 M=normalize(Lmoon3.xyz);float d=dot(m,M);const float rd=.023;float3 X=normalize(cross(float3(0,1,0),M)),Y=cross(M,X);float2 q=float2(dot(m,X),dot(m,Y))/rd;float q2=dot(q,q);if(d>0&&M.y>-.05){float day=smoothstep(0,.25,Lsun3.y);if(q2<1){float3 s=float3(q,sqrt(1-q2));float ph=Lmode.w*6.2831853;float l=smoothstep(-.03,.35,dot(s,float3(sin(ph),0,-cos(ph))));float sp=n3(s*3.1+2)*.6+n3(s*8+5)*.3+n3(s*21)*.1;c=lerp(c,0,.8*n)+float3(1.0,.97,.90)*(.45+.65*smoothstep(.30,.62,sp))*(l+.02)*lerp(1.5,.25,day);}
   c+=float3(.55,.68,1)*n*(.05*exp(-(sqrt(q2)-1)*.55*step(1,q2))+.010*exp(-sqrt(q2)*.09));}}
 if(up){float d=dot(r,normalize(Lsun3.xyz));float a=acos(clamp(d,-1,1));float3 S=Lsun3.w>-1?exp(-float3(.040,.075,.155)*.9/(max(Lsun3.y,0)+.055)):1;float on=smoothstep(-.035,.01,Lsun3.y);c+=S*on*(smoothstep(.0085,.0072,a)*60+.9*exp(-a*26)+.25*exp(-a*7));}
 float4 k=up?cldT.SampleLevel(fL,i.u,0):domT.SampleLevel(fW,llOf(m),0);c=c*k.a+k.rgb;return float4(G_(c),1);}
