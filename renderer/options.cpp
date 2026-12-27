// Player settings: the settings file, the frame limiter, and two new rows on the Options page of the game's menu
#include "light.h"
#include "options.h"
#include <mmsystem.h>
namespace opt{
int quality=-1,fps=60,text=100;unsigned w=0,h=0,nowW=0,nowH=0;static bool loaded=false;
void Load(){if(loaded)return;loaded=true;FILE*f=fopen("afterimage.ini","r");if(!f)return;char l[200];int a,b;bool old=true;
  while(fgets(l,sizeof l,f)){if(sscanf(l,"quality=%d",&a)==1)quality=std::clamp(a,0,2);else if(sscanf(l,"fps=%d",&a)==1)fps=a<0?-1:a?std::clamp(a,20,1000):0;else if(sscanf(l,"text=%d",&a)==1){text=std::clamp(a,50,150);old=false;}else if(sscanf(l,"resolution=%dx%d",&a,&b)==2&&a>=800&&b>=600&&a<=16384&&b<=16384){w=a;h=b;}}fclose(f);if(old&&!fps)fps=60;} // files from before the text size had 0 as the untouched default
void Save(){Load();FILE*f=fopen("afterimage.ini","w");if(!f)return;if(quality>=0)fprintf(f,"quality=%d\n",quality);fprintf(f,"fps=%d\ntext=%d\n",fps,text);if(w)fprintf(f,"resolution=%ux%u\n",w,h);else fprintf(f,"resolution=screen\n");
  fprintf(f,"; quality: 0 low, 1 medium, 2 high (F12 in the game)\n; fps: 0 follows the screen, -1 no limit, or a number\n; text: size of menus, names and hints in percent, 50 to 150\n; resolution: screen, or a size such as 1920x1080 (used from the next start)\n");fclose(f);}
// ---- picture sizes the screen can show, in its own proportions
struct Size{unsigned w,h;};static std::vector<Size> sizes;static unsigned sw,sh;
static void Sizes(){if(!sizes.empty())return;DEVMODEA m={};m.dmSize=sizeof m;if(EnumDisplaySettingsA(nullptr,ENUM_REGISTRY_SETTINGS,&m)){sw=m.dmPelsWidth;sh=m.dmPelsHeight;}if(!sw){sw=GetSystemMetrics(SM_CXSCREEN);sh=GetSystemMetrics(SM_CYSCREEN);}
  for(int i=0;;i++){m={};m.dmSize=sizeof m;if(!EnumDisplaySettingsA(nullptr,i,&m))break;if(m.dmBitsPerPel!=32||m.dmPelsWidth<1024||m.dmPelsHeight<720||m.dmPelsWidth<m.dmPelsHeight||(m.dmPelsWidth==sw&&m.dmPelsHeight==sh)||fabsf((float)m.dmPelsWidth*sh/(m.dmPelsHeight*sw)-1)>.03f)continue;bool k=false;for(auto&s:sizes)k|=s.w==m.dmPelsWidth&&s.h==m.dmPelsHeight;if(!k)sizes.push_back({m.dmPelsWidth,m.dmPelsHeight});}
  std::sort(sizes.begin(),sizes.end(),[](Size a,Size b){return a.w!=b.w?a.w<b.w:a.h<b.h;});sizes.push_back({0,0});}
bool Fits(unsigned a,unsigned b){Sizes();for(auto&s:sizes)if(s.w==a&&s.h==b)return true;return false;}
// ---- frame rate
static const int R[]={0,30,60,75,90,120,144,165,240,-1};
unsigned Sync(){return lit::nosync||fps?0:1;}
static void Text();
void Wait(){Text();static LARGE_INTEGER q;static LONGLONG next;if(fps<=0){next=0;return;}if(!q.QuadPart){QueryPerformanceFrequency(&q);timeBeginPeriod(1);}LARGE_INTEGER n;QueryPerformanceCounter(&n);LONGLONG step=q.QuadPart/fps;
  if(!next||n.QuadPart>next+step){next=n.QuadPart+step;return;}while(n.QuadPart<next){LONGLONG ms=(next-n.QuadPart)*1000/q.QuadPart;if(ms>2)Sleep((DWORD)(ms-2));else YieldProcessor();QueryPerformanceCounter(&n);}next+=step;}
// ---- text and menus grow with the picture. The game keeps its 800 x 600 menu pages and name tags at a fixed number of pixels
// on anything larger; its own scaling code for smaller screens works both ways, so it is only allowed to run
static float nT=16,nM=6,nA=50,nP=4,nS=3,nH=16,nW=6;static bool ui=false;
static bool Put(u32 a,const void*v,int n){DWORD o;if(!VirtualProtect((void*)a,n,PAGE_EXECUTE_READWRITE,&o))return false;memcpy((void*)a,v,n);VirtualProtect((void*)a,n,o,&o);FlushInstructionCache(GetCurrentProcess(),(void*)a,n);return true;}
static const u32 Cmp[]={0x411b56,0x411c46,0x411d46,0x411de6,0x411e86,0x411f26,0x411fd6,0x412046};
static float mS=1; // the list of controls measures its words without the menu's scale and would put the mouse pictures on top of them
static float __fastcall hWidth(void*t,void*,const wchar_t*c,int n,float size){return((float(__thiscall*)(void*,const wchar_t*,int,float))0x831130)(t,c,n,size*mS);}
// the chat line lays itself out in pixels of the screen: it is told of a smaller screen, and its positions are enlarged again
static u32 fake=600<<16|800;static float gS=1;static void Text();
template<u32 A>static int __cdecl hBack(int v){return((int(__cdecl*)(int))A)((int)lroundf(v*gS));}
static bool Chat(){static u32 to=(u32)&fake,to2=to+2;int n=0,m=0;struct{u32 a;void*f;}c[]={{0x411dd0,(void*)hBack<0x411dd0>},{0x411f10,(void*)hBack<0x411f10>},{0x411fc0,(void*)hBack<0x411fc0>}};
  for(u32 a=0x570e90;a<0x573bf0;a++){if(*(u8*)a==0xe8)for(auto&x:c)if(a+5+*(u32*)(a+1)==x.a){u32 o=(u32)x.f-a-5;if(!Put(a+1,&o,4))return false;n++;break;}
    u32 v=*(u32*)a;if(v==0xe85058||v==0xe8505a){if(!Put(a,v==0xe85058?&to:&to2,4))return false;m++;a+=3;}}
  for(u32 a=0x56f000;a<0x570e90;a++)if(*(u8*)a==0xe8&&a+5+*(u32*)(a+1)==0x411fc0){u32 o=(u32)c[2].f-a-5;if(!Put(a+1,&o,4))return false;n++;}
  Log("chat line: %d sizes, %d screen reads",n,m);return n==99&&m==7;}
static void(__fastcall*oBub)(void*,void*,float,float,float);static void __fastcall hBub(void*t,void*e,float w,float h,float s){Text();oBub(t,e,w*gS,h*gS,s*gS);}
static void TextInstall(){struct F{u32 a;u8 op;u32 c;float*v;}f[]={{0x762ba5,0x0d,0x8ab6e8,&nT},{0x762bbf,0x0d,0x8ab35c,&nM},{0x762cad,0x25,0x8c6ca4,&nA},{0x762cc9,0x0d,0x8ab418,&nP},{0x762e79,0x25,0x8ab6e8,&nH},{0x762ec5,0x05,0x8c2c50,&nS},{0x762edd,0x25,0x8c2c50,&nS},{0x762f3e,0x05,0x8ab35c,&nW},{0x762f4d,0x25,0x8ab6e8,&nH},{0x762f5c,0x25,0x8ab35c,&nW}};
  bool k=true;for(u32 a:Cmp)k&=*(u8*)a==0x3d&&*(u32*)(a+1)==800;for(auto&x:f)k&=*(u8*)x.a==0xd8&&*(u8*)(x.a+1)==x.op&&*(u32*)(x.a+2)==x.c;k&=!memcmp((void*)0x53c171,"\x8d\x68\x20",3)&&!memcmp((void*)0x53c17a,"\x8d\x7e\x20",3)&&*(float*)0x8ab600==850&&*(float*)0x8ab5fc==650;
  if(k)for(auto&x:f)k&=Put(x.a+2,&x.v,4);for(u32 a:{0x51290eu,0x51294au}){bool c=*(u8*)a==0xe8&&a+5+*(u32*)(a+1)==0x831130;u32 o=(u32)&hWidth-a-5;k&=c&&Put(a+1,&o,4);}k=k&&Chat()&&eng::Hook(0x575e20,(void*)hBub,(void**)&oBub,"\xd9\x44\x24\x04\x8b\x44\x24\x0c",8);ui=k;Log("text size %s",k?"follows the picture":"FAILED");}
static void Text(){static u32 last=0;static int lt=0;u32 z=*(u32*)0xe85058;if(!ui||(z==last&&lt==text))return;last=z;lt=text;float W=z&0xffff,H=z>>16,t=text*.01f;if(W<320||H<200)return;
  // t=1: a page fills five sixths of the height, at least its original size, at most the whole picture
  float s=std::max(1.f,std::min({W/850,H/720*t,H/610}));bool big=s>1;mS=s;u32 lim=big?0x7fffffff:800;float a=big?W/s:850,b=big?H/s:650;Put(0x8ab600,&a,4);Put(0x8ab5fc,&b,4);for(u32 c:Cmp)Put(c+1,&lim,4);
  float n=std::max(1.f,H/800*t);gS=n;fake=(u32)lroundf(H/n)<<16|(u32)lroundf(W/n);nT=16*n;nM=6*n;nA=50*n;nP=4*n;nS=3*n;nH=16*n;nW=6*n;u8 c=(u8)std::min(120.f,32*s);Put(0x53c173,&c,1);Put(0x53c17c,&c,1);Log("text: picture %.0fx%.0f, menus x%.2f, names x%.2f",W,H,s,n);}
// ---- the menu. Controls are the game's own classes; they join the page that is being built when they are made
struct Ctl{void*vt;int ime,x0,y0,x1,y1,id,style,size;wchar_t label[256];};static_assert(offsetof(Ctl,label)==0x24);
static Ctl*rB,*rL,*rR,*fB,*fL,*fR;
static void Labels(){if(!rB)return;unsigned a=w?w:sw,b=h?h:sh;bool later=nowW&&(a!=nowW||b!=nowH);swprintf(rB->label,255,L"%ls: %u x %u%ls",L"Resolution",a,b,later?L" (restart)":L"");
  if(fps==0)swprintf(fB->label,255,L"Frame Rate: Screen");else if(fps<0)swprintf(fB->label,255,L"Frame Rate: Unlimited");else swprintf(fB->label,255,L"Frame Rate: %d",fps);}
static void StepR(int d){Sizes();int n=sizes.size(),i=n-1;for(int k=0;k<n;k++)if(sizes[k].w==w&&sizes[k].h==h)i=k;i=(i+d+n)%n;w=sizes[i].w;h=sizes[i].h;Save();Labels();Log("menu: resolution %ux%u from the next start",w?w:sw,h?h:sh);}
static void StepF(int d){int n=sizeof R/4,i=0;for(int k=0;k<n;k++)if(R[k]==fps)i=k;fps=R[(i+d+n)%n];Save();Labels();Log("menu: frame rate %d",fps);}
// every page of the options calls this first with whatever happened to its controls
static int(__cdecl*oEv)(int,void*,Ctl*,int,int);
static int __cdecl hEv(int e,void*b,Ctl*c,int x,int y){if(e==1&&c&&c->id>=900&&c->id<=905){int i=c->id-900,d=i%3==1?-1:1;if(i<3)StepR(d);else StepF(d);}return oEv(e,b,c,x,y);}
static void*New(int n){return((void*(__cdecl*)(int,const char*,int))0x7DB790)(n,"options",1);}
static Ctl*Button(int id,int y){void*p=New(0x244);if(!p)return nullptr;Ctl*b=((Ctl*(__thiscall*)(void*,int,int,int,int,int,const wchar_t*,int))0x4098B0)(p,id,230,y,340,30,L" ",0);b->size=((int(__cdecl*)())0x407A00)();return b;}
static Ctl*Arrow(int id,int x,int y,int style){void*p=New(0x25C);if(!p)return nullptr;Ctl*b=((Ctl*(__thiscall*)(void*,int,int,int,const wchar_t*,int,int,int))0x40D260)(p,id,x,y,L" ",32,0,style);return b;}
static void(__cdecl*oTabs)(int);
static void __cdecl hTabs(int t){if(t==1){Load();Sizes();rB=Button(900,285);rL=Arrow(901,190,284,2);rR=Arrow(902,578,284,3);fB=Button(903,325);fL=Arrow(904,190,324,2);fR=Arrow(905,578,324,3);if(!rB||!rL||!rR||!fB||!fL||!fR)rB=nullptr;Labels();}oTabs(t);}
static void Y(Ctl*c,int y){if(!c)return;c->y1+=y-c->y0;c->y0=y;} static void X(Ctl*c,int a,int b){if(c){c->x0=a;c->x1=b;}}
static void(__fastcall*oInit)(u8*);
static void __fastcall hInit(u8*t){oInit(t);if(!rB)return;auto C=[&](int o){return*(Ctl**)(t+o);};bool sound=C(0x2c)->y0>200; // the game itself moves the video part up when there is no sound
  int y=sound?245:120;if(sound){Y(C(0x10),108);Y(C(0x14),148);Y(C(0x2c),195);}Ctl*b=C(0x44),*l=C(0x18),*r=C(0x1c);if(l->x0>r->x0)std::swap(l,r);Y(b,y);Y(l,y-1);Y(r,y-1);X(b,230,570);X(l,190,222);X(r,578,610);
  Y(rB,y+40);Y(rL,y+39);Y(rR,y+39);Y(fB,y+80);Y(fL,y+79);Y(fR,y+79);Labels();}
void Install(){TextInstall();bool k=eng::Hook(0x53F540,(void*)hTabs,(void**)&oTabs,"\x83\xec\x10\x8b\x0d\x1c\xcd\xc4\x00",9)&&eng::Hook(0x515690,(void*)hInit,(void**)&oInit,"\x83\xec\x08\x53\x56",5)&&eng::Hook(0x53F3E0,(void*)hEv,(void**)&oEv,"\x8b\x44\x24\x04\x83\xf8\x01",7);Log("options page %s",k?"installed":"FAILED");}
}
