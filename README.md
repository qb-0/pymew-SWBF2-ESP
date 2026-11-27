# Star Wars Battlefront II ESP + Aimbot

A configurable external ESP and aimbot for Star Wars Battlefront II powered by [pymew](https://github.com/qb-0/pymew).

<img src="assets/swbf2.png" alt="Star Wars Battlefront II ESP" width="800">

## Features

- Box ESP
- Bone ESP
- Names, distances and classes
- HP bars
- Snaplines
- Vehicle ESP
- Separate colors for enemies, visible enemies, teammates and bones
- Live filters for teammates, vehicles, bones, names, distances and classes
- Aimbot with smooth and track mode
- Ingame ImGui menu

## Installation

- Install Python (64bit)
- Install [pymew](https://github.com/qb-0/pymew):
  ```
  pip install pymew
  ```
- Install `imgui_bundle`:
  ```
  pip install imgui_bundle
  ```

## Instructions

Start Star Wars Battlefront II in windowed or borderless windowed mode and launch with:

```
python main.py
```

### Menu

The ingame menu can be opened by pressing `INSERT`, the overlay is closed with `END`:

<img src="assets/swbf2menu.png" alt="Star Wars Battlefront II ESP menu" width="300">

### config.ini

Startup options are stored in the config file next to `main.py`:

```ini
[esp]
enabled = True
show_teammates = False
show_vehicles = True
snaplines = True
bones = True
health_bar = True
names = True
distance = True
classes = True
box_style = corner
box_thickness = 1.1
text_size = 12.0
enemy_color = 235,72,72,255
visible_color = 90,220,130,255
team_color = 90,160,235,255
snapline_color = 230,235,245,255
bone_color = 235,72,72,255
bone_visible_color = 90,220,130,255

[aimbot]
enabled = False
disable_in_vehicle = False
mode = smooth
key = right
smooth = 3.0
gain = 1.0
fov = 160.0
max_distance = 500.0
visible_only = True
include_team = False
draw_fov = True

[menu]
fps = 144
menu_key = insert
exit_key = end
```

## Project layout

```
main.py            entry point
sdk/
  process.py       process wrapper, reads and AOB scans
  structs.py       pymew struct layouts and pointer chains
  camera.py        view-projection matrix and world-to-screen
  entity.py        per frame entity snapshot
  game.py          static discovery and world snapshot
src/
  app.py           overlay loop
  aimbot.py        aimbot
  config.py        config load and save
  esp.py           ESP renderer
  menu.py          ImGui menu
```