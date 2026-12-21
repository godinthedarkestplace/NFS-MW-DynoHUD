<img width="1769" height="1133" alt="dynamometer2" src="https://github.com/user-attachments/assets/8d773985-a3dd-4c1e-80c9-fb918038f1bb" />

# NFS-MW-DynoHUD

>In-game dyno telemetry, Blacklist performance ranking, DMC-style combo scoring for **Need for Speed: Most Wanted (2005)**.

---

### Main

Reads live mechanical output straight from `IEngine::GetHorsePower()` and `ITransmission::GetDriveTorque()`, cross-referenced with your car's exact VltEd `engine` torque curve.
Graphs the output real-time.

(HP, WHP, TQ, PSI, NOS, Acceleration, 0-X time.)

### Performance Index

Calculates your car's performance by taking into accordance its horsepower, mass, grip, as well as that of Blacklist members and stock cars available in the car lot. (Compatible with modded vehicles.)
Blacklist and car lot PI scores are displayed in separate tabs.

Shop opens a window that displays any upgrades your car may have, with calculations to its PI score, horsepower, and theoretical max. speed change.

(Note: Initial evaluations are false in the garage. Once the car is driven in free roam/quick race, its statistics are updated and saved to dyno_hp_cache.json for later use.)

### Devil May Cry inspired Combo counter

Scoring activates at 150 km/h (`1 pt/s`) and scales up through 200 km/h (`5x`), 250 km/h (`10x`), 300 km/h (`20x`), 350 km/h (`100x`), and 400 km/h (`300x`).

Falling below your rank's required speed floor triggers progressive point drain

D: No drain
C: `< 150 km/h`: `-50 pts/s`

B: `< 150 km/h`: `-100 pts/s` | `< 200 km/h`: `-50 pts/s`

A: `< 150 km/h`: `-200 pts/s` | `< 200 km/h`: `-100 pts/s` | `< 250 km/h`: `-50 pts/s`

S: `< 150 km/h`: `-600 pts/s` | `< 200 km/h`: `-300 pts/s` | `< 250 km/h`: `-150 pts/s` | `< 300 km/h`: `-50 pts/s`

SS: `< 150 km/h`: `-800 pts/s` | `< 200 km/h`: `-400 pts/s` | `< 250 km/h`: `-200 pts/s` | `< 300 km/h`: `-100 pts/s`

SSS: `< 150 km/h`: `-2000 pts/s` | `< 200 km/h`: `-1000 pts/s` | `< 250 km/h`: `-500 pts/s` | `< 300 km/h`: `-250 pts/s`

Scoring goes up to a maximum of 20000 points.

Other methods for gaining points/penalties:

Near misses grant base +25 scaled by speed tier (1x / 2x / 3x / 5x / 10x / 15x).

Cop Takedowns, Scaled by Heat level (+25 at Heat 1 up to +500 at Heat 5).

Cop Dodges / Pursuit Breakers grant 250 points.

Slipstream (Drafting within 22m) grants 35 points/second.

Engaging Speedbreaker in high-speed traffic grants 250 points.

Dropping more than 50% speed immediately halves your score (-50%). Minor wall scrapes are ignored.

Grace period before point drain starts exists for 0.5 seconds to account for cornering, 1.5 seconds after a cop car is destroyed.


---

## Default Hotkeys

| Key | Action |
| :---: | :--- |
| **`F4`** | Toggle **Shop Calculations** |
| **`F5`** | Toggle **Combo-Only Mode** |
| **`F6`** | Toggle **Enable Click Through**|
| **`F7`** | Toggle **Mini Mode** (compact BHP / TQ / NOS / PSI - no graphs) |
| **`F8`** | Toggle **Mini Combo Panel** |
| **`F9`** | **Reset Dyno Session** |
| **`F10`** | Toggle **Screen-Edge Vignette** (flashing lights warning)|
| **`F11`** | Open **In-Game Settings Window** (toggle graphs, custom rank colors, units) |
| **`F12`** | Open **Blacklist PI Ladder & Stock Car Catalog** |
| **`Esc`** | Exit HUD |

---

## Installation

1. Make sure your Need for Speed: Most Wanted is running **v1.3 English (`speed.exe`)** with an ASI Loader (included with widescreen fixes or Redux 3.04).
2. Set your game to **Borderless Windowed Mode** (in `scripts\NFSMW_WidescreenFix.ini`, set `WindowedMode = 1` or `2`).
3. Copy `NFSMW_DynoBridge.asi` into your game's **`scripts\`** folder.
4. Run `NFSMW_DynoHUD.exe` anywhere (or `python nfsmw_dyno_hud.py`).

---

## Credits
- **`NFSPluginSDK`** by **Berkay Yigit ([@berkayylmao](https://github.com/berkayylmao))**

## Screenshots

<img width="691" height="628" alt="Screenshot 2026-12-14 190515" src="https://github.com/user-attachments/assets/b5454ab1-95f8-4fef-962b-1fe260fefd55" />
<img width="686" height="628" alt="Screenshot 2026-12-14 191547" src="https://github.com/user-attachments/assets/1f4465c5-7170-4c66-9c0e-db7ce15cfde7" />
<img width="432" height="556" alt="Screenshot 2026-12-14 191515" src="https://github.com/user-attachments/assets/70469161-cb3b-4979-8a41-603ee2ee7aa5" />
<img width="691" height="635" alt="Screenshot 2026-12-14 190533" src="https://github.com/user-attachments/assets/42a3bd67-872f-4610-a361-63efd5b0ef1a" />


<img width="800" height="450" alt="NFSMW_2026 12 14-19 22-ezgif com-video-to-gif-converter(2)" src="https://github.com/user-attachments/assets/a4d876eb-5c6a-4588-8ef1-7e6855a7462a" />
<img width="800" height="450" alt="NFSMW_2026 12 14-19 22-ezgif com-video-to-gif-converter(3)" src="https://github.com/user-attachments/assets/d1e83472-be19-49de-bf84-e158ee93bbfd" />


