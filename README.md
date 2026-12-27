# AFTERIMAGE

**The game I remember never quite existed.**

An afterimage is what stays in your eyes after you look away.

I was a child when I first played *Black & White*, about 25 years ago, and I loved that game. I loved the island, the villagers, the giant creature that watched me and learned. Then I grew up and carried it around in my head for years.

When I finally went back, I was surprised. It was not the game I remembered. In my memory the mountains had cliffs and rivers, the grass moved, the creature had real fur, and storms rolled in over a real sea. None of that had been on the screen. A child's imagination had filled it in, and over the years I forgot which part was the game and which part was me.

This mod is my attempt to put that memory on the screen. It is not how the game looked. It is how I saw it.

---

## What it changes

Only the look. The story, the rules, the voices and the music stay exactly as they were.

- **Land:** mountains, cliffs, beaches and sea floor with far more detail, on the story islands and the three skirmish maps
- **Nature:** new trees, plants, rocks and moving grass
- **Buildings:** the villages of all the tribes, their temples, wonders and everyday objects
- **Your temple:** detailed outside and inside, and it still changes with your good and evil deeds
- **Creatures:** finer faces, hands, feet and fur, still moving with the game's own animations
- **Your two advisers and your hand**
- **Light and weather:** sun and shadows, sky, clouds, fog, water, fire, rain and snow

## Before and after

A few examples, not everything. Left is the original game, right is the same moment with Afterimage.

### The islands

**First island**

![First island: original on the left, Afterimage on the right](images/island1-coast.jpg)

**Second island**

![Second island: original on the left, Afterimage on the right](images/island2.jpg)

**Second island, a village in the mountains**

![Second island, a village in the mountains: original on the left, Afterimage on the right](images/island2-village.jpg)

**Third island**

![Third island: original on the left, Afterimage on the right](images/island3-village.jpg)

**Third island, the tower**

![Third island, the tower: original on the left, Afterimage on the right](images/island3-tower.jpg)

### Buildings, nature and creatures

**The first village**

![The first village: original on the left, Afterimage on the right](images/village.jpg)

**Your temple**

![Your temple: original on the left, Afterimage on the right](images/temple.jpg)

**The gate**

![The gate: original on the left, Afterimage on the right](images/gate.jpg)

**The forest**

![The forest: original on the left, Afterimage on the right](images/forest.jpg)

**The creatures**

![The creatures: original on the left, Afterimage on the right](images/creatures.jpg)

<sub>Screenshots of *Black & White*, © Electronic Arts / Lionhead Studios. Shown only to compare the look. All rights belong to their owners, and I claim none.</sub>

## What you need

| | |
|---|---|
| **The game** | Your own, legally obtained copy of *Black & White* (2001), English edition |
| **Game version** | Updated with the unofficial fan patch **1.42**. The installer checks this and stops if the version is different |
| **System** | 64-bit Windows 10 or 11, or Linux with Proton (umu-launcher) or Wine |
| **Graphics card** | Direct3D 11, 4 GB of memory or more recommended |
| **Memory** | 16 GB recommended for the installation |
| **Free space** | 9 GB during installation, about 5 GB afterwards |

I could only test it on my own PC: Ryzen 7 7800X3D, Radeon RX 7900 series, 32 GB of memory. There it runs at about 60 frames per second. On weaker hardware I don't know yet; F12 lowers the quality.

**This mod does not contain the game and cannot run without it.** Please do not ask me where to download it.

### About patch 1.42

The mod needs one exact version of the game: the English edition with the **Unofficial Patch 1.42** by Handsome Matt, a free fan patch that makes the game run on modern Windows. It is not my work, it is not included here, and I am not connected to its author. You can find it on the fan community site bwgame.net.

Its author gives this order:

1. Install the game from your own copy.
2. Install the official patch **1.10**, then the official patch **1.20**.
3. Do **not** install 1.30.
4. Install the unofficial patch **1.42**.

How to check: the game folder should contain `readme-patch-v142.txt`, and the game should start normally. The Afterimage installer also checks the version itself. If it is a different one, it tells you and changes nothing. *Creature Isle* is not supported.

### About Windows

I have to be honest here: I have Linux, so I wasn't able to test this on real Windows. What I could do is run the Windows installer and the game through Proton, and there everything worked. I think it will work on Windows too, but I can't promise it. If you try it, please open an issue and tell me how it went, also when it just works.

## Installation

The mod does not include any of the game's files. Some parts, such as the creatures, are therefore built on your computer from your own copy. That is why installing takes a while: about 10 to 20 minutes on a fast PC (16 threads, 32 GB of memory), and longer on a slower one.

Since version 1.4 I also check the graphics code with Microsoft's own compiler, the one real Windows uses. Before that, a mistake that only shows up on Windows kept the new graphics switched off there.

### Windows

1. Install the game and its patches (see [About patch 1.42](#about-patch-142)), and start the game once to see that it works.
2. If the game is inside `Program Files`, move it to a normal folder such as `C:\Games`. Windows blocks changes in `Program Files`.
3. Download **`Afterimage-1.5.zip`** from the **Releases** page. The green "Code → Download ZIP" button is *not* enough: it only gives you the source code.
4. Extract the whole ZIP to any folder.
5. Double-click **`Install.cmd`** and confirm the game folder, or paste its path.
6. Wait until it says `Done`. You can close the window at any time and start it again later; it continues where it stopped.
7. Start the game with **`Play Afterimage.cmd`** in the game folder.

You can delete the extracted ZIP folder afterwards, but keep `Uninstall.cmd` and the folders beside it if you want to remove the mod automatically later.

### Linux

1. Follow steps 1, 3 and 4 above. You need Python 3.10 or newer, and `umu-run` or `wine`.
2. Run `./install.sh "/path/to/the game"`. The first time, it downloads a few Python libraries into its own folder.
3. Start the game with `play-afterimage.sh` in the game folder. The first start sets up a separate Wine prefix.

## Playing

| Key | |
|---|---|
| **`** (the key above Tab) | Switch between Afterimage and the original look, at any time |
| **F12** | Quality: low, medium, high |

**Resolution and frame rate** are in the game menu: press Escape and click **Options**. The frame rate changes at once, a new resolution from the next start. The limit is 60 frames per second unless you change it; "Screen" follows your monitor. Menus and text grow with the resolution. To make them larger or smaller, close the game and change `text=100` in `afterimage.ini` in the game folder, anywhere from 50 to 150.

The game starts in full screen at the size of your screen. If you prefer a window, set the environment variable `AFTERIMAGE_WINDOW=1` before starting. On Linux: `AFTERIMAGE_WINDOW=1 ./play-afterimage.sh`, and for another window size add for example `WIDTH=2560 HEIGHT=1440` on the very first start.

The original game is still there. Start it the way you always did and it looks as it did in 2001. Saved games work in both.

## Updating from an older version

Download the new package and run the installer again on the same game folder. It replaces the old version. Your saved games stay.

## Uninstalling

Run **`Uninstall.cmd`** (Linux: `./uninstall.sh "/path/to/the game"`). It removes exactly the files that were added. None of the game's own files are ever changed, and your saved games stay.

## If something goes wrong

- **"runblack.exe is not the version this mod was made for":** patch 1.42 is missing, patch 1.30 was installed, or another mod changed the program. See [About patch 1.42](#about-patch-142).
- **Building a piece fails:** usually too little memory. Close other programs and run `Install.cmd --jobs 1` from a command window.
- **"No permission to write":** move the game out of `Program Files`.
- **The game shows the old graphics on Windows:** versions 1.0 to 1.3 had this mistake. Install 1.4 or newer. If the new graphics cannot start, the game now says so, and the reason is in `afterimage.log`.
- **Text too small or too large:** change `text=100` in `afterimage.ini`.
- **Slow:** press F12 for a lower quality level.
- **Antivirus warning:** small, unknown game files often cause false alarms. The complete source code of `AFTRM.dll` is in [`renderer/`](renderer/), so you can read it or build it yourself. If you are unsure, do not install the mod.
- **Anything else:** open an issue and attach `afterimage.log` from the game folder. Please never attach files of the game.

---

## Legal notice

**Please read this before you download, install or share anything here.**

**1. All credit and all rights belong to others.** *Black & White* was created by **Lionhead Studios** and published by **Electronic Arts**. The game, its name, story, characters, creatures, designs, music, sounds, texts, program code, logos and trademarks are the property of Electronic Arts Inc., Lionhead Studios and their respective owners and successors. Everything that makes this game worth remembering is their work, not mine.

**2. I claim no rights in the game.** I claim no ownership of, or authorship in, *Black & White* or any part of it. Where this mod follows the look or the design of the game, all rights in that look and design stay with their owners. Nothing here transfers or grants any right to the game.

**3. This is unofficial.** This is a private, non-commercial fan project. It is **not** made, approved, sponsored, supported or endorsed by Electronic Arts, Lionhead Studios, Microsoft or any other company, and it has no connection to them. Names and trademarks are used only to say which game this mod is for. Please do not contact these companies for support.

**4. No game files are included.** This download contains no program files, models, textures, sounds, music or other files of the original game. It is useless on its own. Parts that depend on the original are made on your computer, from the copy you already own.

**5. You need your own legal copy.** You may use this mod only with a legally obtained copy of the game. This project does not provide, link to or help with unauthorised copies, and does not remove or bypass any copy protection. You are responsible for following the law in your country and the licence agreement of your game.

**6. It is free, and it must stay free.** I do not sell this mod, I earn nothing from it, and I do not accept donations for it. **Nobody may sell it**, charge for access to it, put it behind a paywall, bundle it with anything that is sold, or use it in any other commercial way, whether whole, in part or changed.

**7. Do not share your installed game.** What the installer builds on your computer is partly made from the original game. It is for your personal use only. Do not upload or pass on those files, the prepared program file, or a game folder with the mod installed. Share the link to this page instead.

**8. No warranty.** The mod is provided "as is", without any warranty. You use it at your own risk. As far as the law allows, I am not liable for any damage, lost data or other consequences. Keep a backup of your game and your saved games.

**9. For rights holders.** This project was made with respect and affection, and I have no wish to harm anyone's rights. If you own rights in the game and object to anything here, please open an issue on this GitHub page. I will answer promptly and will remove the material in question, or the whole project, on request.

### About the models and designs

The models in this mod show things that Lionhead Studios invented: the creatures, the villages and the temples. I want to be very clear about what that means.

**I claim no rights in any of it.**

- The creatures, characters, buildings, temples, objects, places and their designs belong to **Electronic Arts, Lionhead Studios and their respective owners**. That stays true for every model, texture and picture in this mod that shows them, no matter who made the file.
- I claim no ownership, copyright, trademark, design right or any other right in those designs, and I don't present them as my own ideas. They are not. I only rebuilt how I remembered them.
- Nobody gets any right to those designs from me, because I have none to give. Please don't take the models out of the mod for another game, a product, a 3D print for sale, an asset pack or anything else.

**The models can't be used to play the game.**

- They are not a game, not a part of one that runs, and not a replacement for one. Without an installed original copy of *Black & White* they do nothing at all.
- They are stored in a format made for this mod, and the original game can't load them by itself.
- The download has no game program, story, quests, levels, scripts, rules, animations, voices, music or sounds. All of that comes only from your own copy.
- Some models are deliberately incomplete in the download. The missing parts are filled in on your computer, from your own copy of the game.
- The mod doesn't replace buying the game. It is only of use to people who already have it.

**If the owners object, I will take it down.** I made this out of love for the game, not to compete with it or to earn anything from it. If Electronic Arts or another rights holder doesn't want these models to be public, one message is enough and I will remove them.

### Terms

The terms for using and sharing the mod itself are in [LICENSE.md](LICENSE.md). The mod's name is not connected with any other game or product called "Afterimage".

## Credits

- **Lionhead Studios** and **Electronic Arts**, for the game itself
- **Handsome Matt**, for the unofficial patch 1.42
- The fan community that has documented the game's file formats over the years, including the **openblack** and **bw1-decomp** projects
- **[Poly Haven](https://polyhaven.com)**, for the public-domain photo scans of stone, wood, cloth and ground
- **The Noto Project**, for the hieroglyph font, and the authors of Python, NumPy, SciPy, Numba, Pillow and Zig

Details and licences: [THIRD_PARTY.md](THIRD_PARTY.md)

---

<sub>AI was used for part of the asset and code creation.</sub>
