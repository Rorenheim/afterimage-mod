#pragma once
// Player settings: kept in afterimage.ini, changed on the Options page of the game's own menu (and F12 for the quality)
namespace opt{
 extern int quality,fps,text;            // quality: -1 not chosen. fps: 0 follows the screen, -1 no limit, otherwise pictures per second. text: percent
 extern unsigned w,h;               // wanted picture size, 0 = the screen's own size
 extern unsigned nowW,nowH;         // the size this run uses
 void Load(); void Save(); bool Fits(unsigned w,unsigned h);
 unsigned Sync(); void Wait();      // for Present: sync interval, and the frame limiter after it
 void Install();
}
