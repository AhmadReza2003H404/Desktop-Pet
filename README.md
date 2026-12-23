# 🐾 Desktop Pets

Adopt little animated pets that live on your desktop on **Linux** and **Windows**.
They wander, follow your mouse, sleep, do tricks, and sometimes pounce on each
other for fun. Keep up to **10 pets** at once and choose from **19 pet types** and
**77 looks**.

![A selection of Desktop Pets](docs/gallery.png)

[Install](#install) · [Controls](#controls) · [Care and behaviour](#care-and-behaviour) · [Pet catalogue](#pet-catalogue) · [Saved data](#saved-data) · [Development](#development)

## Install

You need **Python 3.10 or newer**. The installers create a local `.venv`, install
PySide6, add a **Desktop Pets** launcher, and start the app. Keep the project
folder in place after installing because the launcher points to it.

### Linux

Install the Qt/X11 dependencies for your distribution.

```bash
# Ubuntu / Debian / Linux Mint / Pop!_OS
sudo apt install python3-venv libxcb-cursor0 libxkbcommon-x11-0 libxcb-icccm4 libxcb-keysyms1 libxcb-xkb1

# Fedora
sudo dnf install python3 xcb-util-cursor xcb-util-wm xcb-util-keysyms libxkbcommon-x11

# Arch Linux / Manjaro
sudo pacman -S python xcb-util-cursor xcb-util-wm xcb-util-keysyms libxkbcommon-x11
```

Clone the project and run the installer from a desktop session.

```bash
git clone https://github.com/AhmadReza2003H404/Desktop-Pet.git
cd Desktop-Pet
./install.sh
```

<details>
<summary>Manual Linux installation</summary>

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py --install  # optional desktop launcher
.venv/bin/python main.py
```

</details>

On Linux the app uses Qt's X11 backend when `DISPLAY` is available. If you use
Wayland, run it from a session with **XWayland** enabled. On GNOME, the tray icon
typically needs an AppIndicator extension. You can also open Pet House by
right-clicking a visible pet and choosing **Open Pet House…**.

### Windows

1. Install [Python 3.10 or newer](https://www.python.org/downloads/windows/).
2. Clone the repository or download it from GitHub with **Code → Download ZIP**
   and extract it to a folder you want to keep.
3. Double-click `install.bat`. Open **Desktop Pets** from the Start Menu on
   subsequent runs.

<details>
<summary>Manual Windows installation</summary>

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py --install  # optional Start Menu shortcut
.venv\Scripts\python.exe main.py
```

Use `.venv\Scripts\pythonw.exe main.py` to launch without a console window.

</details>

If the tray icon is out of sight, check the taskbar's hidden icons area. The
**Start at login** option uses the current user's Windows Run entry.

### Update an existing installation

Quit Desktop Pets from its menu so it saves your pets. In a Git checkout, run
`git pull --ff-only` from the project folder. If you installed from a ZIP, extract
the new version and run its installer to update the launcher. Then open the app
again. Pet data lives outside the project folder.

## Controls

You start with a cat on the first launch. Click the tray icon or choose
**Open Pet House…** from a pet's right-click menu to manage your pets. In Pet
House, select a species and choose **Adopt** to add it. Use the **Animal**,
**Look**, **Size** and **Hat** controls to customise an existing pet.

| Action | Result |
| --- | --- |
| Click a pet | Pet it and earn friendship points. |
| Rub the pointer over a pet | Stroke it. Sleeping pets stay asleep. |
| Drag a pet | Pick it up. Release while moving to throw it. |
| Double-click a pet | Make it jump. |
| Right-click a pet | Open its actions, care controls, tricks and appearance settings. |
| **Behaviour** in a pet's menu | Choose **Random walk**, **Stay here** or **Follow my mouse**. |
| **Sit here**, **Sleep here** or **Sleep in corner** | Tell the pet where to rest. |
| **Come here!** | Drop a visible pet in from above the pointer. |
| **Hide this pet** or **Hide pet** | Put one pet away. Choose **Show pet** in Pet House to bring it back. |
| **Hide desktop pets** | Temporarily hide all pets. **Show desktop pets** brings back the ones that were individually visible. |
| **Say goodbye to …** | Remove that pet from your collection. The app keeps at least one pet. |

Hiding a pet also hides its food bowl, effects and droppings, and puts away the
ball if that pet threw it. Its individual visibility is remembered across
restarts. The **Show desktop pets** action preserves each pet's individual
visibility setting.

![Pet House with pet controls and previews](docs/pet-house.png)

### Command-line options

Run the following examples from the project folder using your virtual
environment's Python. On Windows, replace `.venv/bin/python` with
`.venv\Scripts\python.exe`.

```bash
.venv/bin/python main.py                 # open with your saved pets
.venv/bin/python main.py --list          # list species and look IDs
.venv/bin/python main.py --install       # install the desktop launcher
.venv/bin/python main.py dragon midnight # set the first pet to a Midnight dragon
```

A species and optional look apply to the first saved pet on startup. If Desktop
Pets is already running, a second launch asks the current session to show its
desktop pets. Use Pet House to change a species while the app is running.

## Care and behaviour

- **Food, energy and happiness.** Feed a pet its favourite food with **Feed**, or
  serve every pet a bowl with **Feed everyone**. Hunger can make pets beg, low
  energy makes them sleepy, and unhappy pets may sulk. Sleep restores energy.
- **Body condition.** Repeated meals while full make pets rounder. Prolonged
  hunger makes them visibly skinnier. Regular feeding helps them return to their
  usual shape. Pet House shows **Skinny**, **Average** or **Round**. Pets never die.
- **Cleanup.** Animals leave one pile of droppings per **three finished meals**.
  The timer starts after the third meal. After about **30 seconds** of active
  simulation, the pet waits until it is awake, grounded and free. Click a pile
  to remove it or use **Clean up** in Pet House to clear all piles at once. The
  Pixel Ghost and Pixel Robot skip this routine. Each pet's partial meal count
  is saved.
- **Play between pets.** Nearby pets in **Random walk** mode sometimes start a
  brief tussle. One pounces, swipes a paw, makes a pretend nip or makes a
  scratching motion. The other hops back and they separate after about a second.
  These gestures are playful and cause no injury.
- **Sleep.** Pets are more likely to nap late at night. On GNOME and Windows,
  the app can also use system idle time to send pets to sleep while you are
  away. Dragons curl up, fold a wing over their head and leave their snout
  peeking out, including the Midnight dragon.
- **Friendship.** Feeding, petting and other interactions earn friendship points.
  Higher levels unlock hats, and seasonal accessories appear around Halloween
  and in December. Pets also celebrate birthdays and milestones.

![Examples of hats and accessories](docs/hats.png)

## Pet catalogue

Choose a look in Pet House or pass its ID on the command line. The IDs below
also appear in `main.py --list`.

| Pet | Species ID | Look IDs |
| --- | --- | --- |
| Cat | `cat` | `tabby`, `gray`, `black`, `siamese`, `tuxedo`, `calico` |
| Kitten | `kitten` | `tabby`, `gray`, `black`, `siamese`, `tuxedo`, `calico` |
| Dog | `dog` | `shiba`, `pug`, `dalmatian`, `husky`, `corgi` |
| Puppy | `puppy` | `shiba`, `pug`, `dalmatian`, `husky`, `corgi` |
| Goat | `goat` | `white`, `brown`, `spotted`, `black` |
| Koala | `koala` | `gray`, `silver`, `chocolate` |
| Panda | `panda` | `classic`, `qinling` |
| Polar Bear | `polar_bear` | `snow`, `cream`, `scarf` |
| Dragon | `dragon` | `jade`, `ember`, `amethyst`, `midnight` |
| Sea Star | `sea_star` | `coral`, `sunshine`, `violet` |
| Parrot | `parrot` | `scarlet`, `budgie`, `blue_and_gold` |
| Duck | `duck` | `duckling`, `mallard`, `snow` |
| Owl | `owl` | `barn`, `snowy`, `tawny` |
| T. rex | `t_rex` | `fern`, `rust`, `blue` |
| Triceratops | `triceratops` | `orchid`, `moss`, `apricot` |
| Stegosaurus | `stegosaurus` | `jade`, `sunset`, `berry` |
| Pixel Ghost | `ghost` | `minty`, `lavender`, `lemon`, `bubblegum`, `sky`, `sheet`, `midnight` |
| Pixel Robot | `robot` | `silver`, `retro_red`, `toy_blue`, `mint`, `gold` |
| Pixel Slime | `slime` | `lime`, `ocean`, `strawberry`, `grape`, `honey`, `golden` |

## Tricks, games and extras

- **Tricks.** Choose **Do a trick!** for a surprise, or open **Tricks** to select
  one. Dragons and birds can take flight, sea stars can spin, and dinosaurs can
  stomp. Pandas roll, goats pronk and headbutt, polar bears belly-slide, and
  koalas can climb the screen edge. Every pet can dance. The pixel pets can
  haunt, bounce or rocket-jump depending on the species.
- **Toys.** **Play ball** throws a shared bouncy ball that pets can chase and
  kick. Drag it to throw it yourself, or double-click it to put it away.
  Toggle the **Laser pointer** to give interested pets another moving target.
- **Dot Dash.** Start a **60-second** round from Pet House or the menu. Regular
  dots are worth 10 points, power dots are worth 50 and give a speed boost,
  and bonus stars are worth 150. The highest score wins.
- **Weather.** Choose snow, rain, autumn leaves, cherry blossoms or fireflies
  for a click-through overlay. **Auto (by season)** uses the calendar month.
- **Achievements.** Track progress toward **22 achievements** in the
  **Achievements** submenu. Try **First flight**, **Clean sweep** or **Full house**.
- **Photos.** Choose **Take a photo** for one pet or **Group photo** for your
  collection. Portraits are saved as PNG files in the **Desktop Pets** folder
  inside your system Pictures folder.
- **Settings.** Mute **Sounds**, enable **Break reminders**, or turn on
  **Start at login** from Pet House or the menu.

![A group photo from Desktop Pets](docs/group-photo.png)

[Trick examples](docs/tricks.png) · [Pixel pet examples](docs/pixel-pets.png)

## Saved data

The app autosaves about every **30 seconds** and saves again on a normal quit.
The save contains your pets, names, looks, sizes, hats, friendship, needs,
individual visibility, droppings, achievements and settings. The ball, laser
and current Dot Dash round are temporary.

| Item | Linux default | Windows default |
| --- | --- | --- |
| Save file | `~/.config/desktop-pets/state.json` | `%APPDATA%\DesktopPets\state.json` |
| Generated sounds | `~/.cache/desktop-pets/` | `%LOCALAPPDATA%\DesktopPets\` |
| Photos | `~/Pictures/Desktop Pets/` | `Pictures\Desktop Pets\` |
| Launcher | `~/.local/share/applications/desktop-pets.desktop` | `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Desktop Pets.lnk` |

On Linux the app respects `XDG_CONFIG_HOME`, `XDG_CACHE_HOME` and
`XDG_DATA_HOME`. To back up or move your collection, quit the app, then copy
`state.json`. Back up the Pictures folder separately if you want to keep
your portraits.

### Troubleshooting

| Symptom | What to check |
| --- | --- |
| Qt cannot load the `xcb` plugin | Install the Linux dependencies above and run from a desktop session with X11 or XWayland. |
| No tray icon | On GNOME, check AppIndicator support. On Windows, check the hidden icons area. A pet's right-click menu also opens Pet House. |
| A pet is missing | Open Pet House and use **Show pet** for that animal. If the desktop was hidden as a group, use **Show desktop pets**. |
| New code is on disk and the old app is still running | Quit the current session from its menu, then open Desktop Pets again. |
| A pet has just eaten and there is no pile | Each pet needs three finished meals. The digestive delay and the pet's current activity determine when it appears. |

### Uninstall

1. Turn off **Start at login** if you enabled it, then choose **Quit**.
2. Remove the app-menu launcher listed above and delete the project folder.
   On Linux, the generated launcher icon is under
   `~/.local/share/icons/hicolor/256x256/apps/desktop-pets.png` by default.
3. Delete the save and sound cache only if you want to discard them. Keep or
   remove the Pictures folder's **Desktop Pets** subfolder separately.

## Development

The project uses Python and PySide6. Install the requirements into `.venv`,
then run the test suite. The tests use Qt's offscreen backend by default.

```bash
.venv/bin/python -m unittest discover -s tests -v
```

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests cover species rendering, feeding and digestion, persistence, hiding
and revealing pets, menus, screen boundaries, tricks and play between pets.
For desktop integration changes, also try the app under your normal display
server and use both the tray and pet context menus.

### Add a pet

Add a module under `species/` with a concrete `Pet` subclass. Set a unique
`species` ID, a display `name` and a list of `variants`. The registry discovers
new species when the app starts. Use the existing renderers for different
styles.

| Renderer | Good starting points |
| --- | --- |
| [Quadruped](render/quadruped.py) | Four-legged designs with shared poses. See [Panda](species/panda.py). |
| [CartoonPet](render/cartoon.py) | Custom drawn shapes, wings or specialised poses. See [Dragon](species/dragon.py) and [the dinosaurs](species/dinosaurs.py). |
| [PixelPet](render/pixel.py) | Sprite grids with palettes and animated faces. See [Slime](species/slime.py) and [Robot](species/robot.py). |

For example, save this as `species/fox.py` and restart the app. The fox will
appear in Pet House and in `main.py --list`.

```python
from PySide6.QtGui import QColor

from render.quadruped import Quadruped


class Fox(Quadruped):
    species = "fox"
    name = "Fox"
    palettes = {
        "red": {"base": QColor(230, 110, 50)},
        "arctic": {"base": QColor(245, 245, 250)},
    }
    variants = list(palettes)
    nose_kind = "dog"
    muzzle = (0.15, 0.33, 0.38, 0.26)
    favorite_food = "fish"
    specials = ["pounce", "zoomies"]

    def behind_head(self, p, c, r, v):
        self.pointy_ears(p, c, r, height=1.5)
```

### Project layout

| Path | Purpose |
| --- | --- |
| `main.py` | Launch the app, list species or install a launcher. |
| `core/` | Behaviour, needs, physics, tricks, friendship, achievements and saving. |
| `render/` | Shared poses, pixel sprites, faces, hats and food. |
| `species/` | Pet appearances and species-specific behaviour. |
| `ui/` | Desktop windows, Pet House, menus, games, weather, sound and photos. |
| `tests/` | Automated behaviour and Qt regression tests. |
| `docs/` | Screenshots and other README assets. |
