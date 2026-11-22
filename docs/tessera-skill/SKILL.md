---
name: esp-screens
description: ESP Screens (CYD, Guition, Waveshare, Hosyond, Sunton, M5Stack Tab5, reTerminal D1001, CrowPanel, SenseCAP, Freenove and WT32) in Home Assistant: order tiles, show alerts, open a page, keep awake.
---

# Tiles, alerts and standby on ESP Screens

Made by ESP Screen Manager (ESP Screens → Settings → Claude). Installing it again from there replaces this file, so changes made here get lost.

Four things Home Assistant can do with the screens: choose what a screen shows ([Tiles](#tiles-on-a-screen)), show an alert (below), open a page ([Open a page on a screen](#open-a-page-on-a-screen)), and wake a screen, put it to sleep or keep it awake ([Standby and brightness](#standby-and-brightness)).

An alert is a card over the whole screen with an icon, a title, a subtitle and one button, or two for a choice. It wakes the screen and stays until someone presses the button or the timeout runs out. A new alert replaces the one showing.

## Tiles on a screen

A screen shows tiles on pages, and a page is a grid of cells whose columns and rows depend on the screen: 2 × 3 on the CYD 2.8-inch, the CYD 2.8-inch, the Guition 4-inch, the Waveshare 4-inch, the Hosyond 4-inch, the Waveshare 4-inch, the Waveshare 4-inch and the SenseCAP 4-inch; 3 × 3 on the Waveshare 4.3-inch, the M5Stack Tab5 5-inch, the Waveshare 5-inch, the Guition 5-inch, the Guition 4.3-inch and the Waveshare 4.3-inch; 5 × 5 on the Guition 10.1-inch, the Guition 10.1-inch, the Guition 10.1-inch, the reTerminal D1001 8-inch, the CrowPanel 10.1-inch and the Waveshare 10.1-inch; 4 × 4 on the Waveshare 7-inch, the Guition 7-inch, the Guition 7-inch, the Waveshare 7-inch, the Sunton 7-inch, the Waveshare 7-inch and the Waveshare 7-inch; 2 × 2 on the Waveshare 3.5-inch, the Guition 3.5-inch, the Freenove 4-inch and the WT32 3.5-inch lying down, other grids standing up, or the grid its owner chose in the editor. A screen has at most 8 pages and 64 tiles, one per cell, or more on a board with the memory for them (up to 24 pages and 128 tiles, or 16 pages and 256 tiles), and a heavy tile such as a forecast or a media player takes more of a screen's memory than a light, so a screen full of them holds fewer; firmware before 0.2.62 holds twenty tiles. The screen's own sensor (below) says its `columns`, `rows`, `max_pages` and `max_tiles`, so read it before counting, and an add that does not fit is refused with the reason. A tile is single, double-width or full-page: a double-width one takes two cells side by side, a full-page one takes a whole page of its own and is one big button, so someone can switch a light by pushing anywhere on the screen without looking. A `controls` choice, a small slider or a graph sits at the bottom of that page (a full-page tile shows no control unless you choose one).

Fire one of these events and ESP Screens changes that screen and sends it right away, the same way its own editor does.

| Event | What it does |
|---|---|
| `esp_screens_add_tile` | Puts an entity on a screen as a new tile |
| `esp_screens_remove_tile` | Takes a tile off a screen |
| `esp_screens_move_tile` | Moves a tile to another page or spot |
| `esp_screens_order_tiles` | Puts tiles in the order you give |

```yaml
actions:
  - event: esp_screens_add_tile
    event_data:
      screen: living room
      entity: vacuum.s8
```

### What you can put in the event

| Field | Meaning |
|---|---|
| `screen` | Which screen: its device name, the name Home Assistant shows, its area, or the title on the screen. With one screen paired you can leave this out. |
| `entity` | The entity the tile shows. Use the real entity ID; never invent one. |
| `name` | A name of your own on the tile; leave it out to keep Home Assistant's. |
| `page` | Page, counted from 1. Without a spot the tile takes the first free one on that page. |
| `row`, `column` | An exact spot on that page: the row counted from 1, and the column as a number counted from 1 or as `left` or `right` (the first and the last column; `middle` on a screen with three). |
| `slot` | An exact spot as the screen's sensor counts it, from 0 up to its pages times its cells minus one: instead of `page`, `row` and `column`. |
| `from_page`, `from_slot` | Only for `esp_screens_move_tile`: which copy of an entity that is on several tiles to move (see below). |
| `size` | `single`, `wide`, `tall` (two rows), `square` (two by two) or `full` (the whole page). On firmware 0.19.0 or newer also any other rectangle the grid holds, as columns x rows, such as `1x3` or `3x2`. |
| `controls` | What you can operate on the tile itself (see below). |
| `display` | How the tile draws itself (see below). On a screen that draws pictures (every board but the CYD 2.8-inch, the CYD 2.8-inch, the Waveshare 3.5-inch, the Hosyond 4-inch, the SenseCAP 4-inch and the Freenove 4-inch) a camera or image tile takes `live` (firmware 0.2.77 or newer): its live picture, over the whole tile from firmware 0.3.7 (in the icon's place before), with `refresh` 5, 10, 15 or 30 (seconds), `fit` `contain` for the whole picture and `overlay` `none` for no name on it; a media player tile takes `cover` (firmware 0.2.78 or newer): the album cover of what plays in the icon's place. |
| `icon`, `color` | An icon from the list further down, and one of the pastel colors. |
| `tap` | What a tap does: `auto`, `detail` (open the card), `toggle`, `action` or `none`. `toggle` works for anything Home Assistant can toggle for that entity, such as a light, a cover (open, close, or stop while it moves) or a speaker that turns on and off. Holding the tile still opens its card. An automation (firmware 0.7.0 or newer) also takes `run`: `auto` switches it on or off and holding the tile runs its actions (as Home Assistant's Run actions does, conditions skipped), `run` does it the other way round. |
| `action`, `data` | Perform action: an action Home Assistant offers for the tile's own entity, such as `cover.set_cover_position`, with `data` for its fields (`position: 50`). Giving `action` sets `tap` to `action`. The target is always the tile's entity. Only actions and fields Home Assistant lists for that entity are accepted; the answer says what is missing. |
| `entities` | Only for `esp_screens_order_tiles`: the entities in the order you want them. |

A tile with a control, a forecast or a sun path is drawn double-width on its own; you don't have to ask for that.

A navigation tile goes to another page: add the entity `screen.page_3` (for page 3, `screen.page_1` and up, as far as the screen's `max_pages` goes) with a `name` such as "Heating"; it shows an arrow (or an `icon`), its name and the page number, and a tap opens that page. Handy as a menu on page 2 when page 1 is one full-page light switch. It is single or double width, never full-page.

On firmware 0.16.0 or newer an entity can be on a screen more than once, such as a light as a small tile on page 1 and with its slider on page 3, or a `screen.page_1` named "Back" on every other page. `esp_screens_add_tile` always puts a new tile on the screen, also when the entity is there already; to change a tile, remove it and add it again with what it should have. Only the bedside clock (`screen.nightstand`) is on a screen once. On older firmware an entity is on a screen once (a navigation tile once per page from firmware 0.2.65), and adding it again changes the tile that is there, or moves it when you name another place.

When an entity is on several tiles, say which copy you mean: `page` or `slot` for `esp_screens_remove_tile`, `from_page` or `from_slot` for `esp_screens_move_tile` (its `page` and `slot` say where to), and in `esp_screens_order_tiles` each time you name it takes the next copy. An event that doesn't say acts on the first copy, the one with the lowest `slot` in the sensor.

### What a tile can do, per kind of entity

| Entity | `controls` |
|---|---|
| `automation` | `toggle` (on/off switch), `run` (run button) |
| `button` | `run` (press button) |
| `climate` | `setpoint` (temperature − / +), `mode` (mode keys), `setpoint_mode` (temperature − / + and mode keys) |
| `cover` | `buttons` (open, stop, close), `position` (position slider), `tilt` (slat tilt), `buttons_tilt` (open, stop, close and slat tilt), `position_tilt` (position and slat tilt) |
| `fan` | `toggle` (on/off switch), `speed` (speed slider) |
| `humidifier` | `setpoint` (humidity − / +), `slider` (humidity slider), `mode` (mode keys), `setpoint_mode` (humidity − / + and mode keys), `toggle` (on/off switch) |
| `input_boolean` | `toggle` (on/off switch) |
| `input_button` | `run` (press button) |
| `input_number` | `stepper` (value − / +), `slider` (slider) |
| `input_select` | `stepper` (previous / next choice) |
| `light` | `toggle` (on/off switch), `brightness` (brightness slider), `presets` (presets), `brightness_presets` (brightness slider and presets) |
| `media_player` | `volume` (volume and mute), `playback` (previous, play/pause, next), `volume_playback` (volume and previous, play/pause, next) |
| `number` | `stepper` (value − / +), `slider` (slider) |
| `remote` | `toggle` (on/off switch) |
| `scene` | `run` (activate button) |
| `script` | `run` (run button) |
| `select` | `stepper` (previous / next choice) |
| `switch` | `toggle` (on/off switch) |
| `timer` | `buttons` (start/pause and cancel) |
| `vacuum` | `buttons` (start, stop, dock), `map` (map), `rooms` (rooms to pick), `routines` (routines), `map_rooms` (map and rooms) |

| Entity | `display` |
|---|---|
| `calendar` | `standard` |
| `camera` | `standard`, `live` |
| `image` | `standard`, `live` |
| `media_player` | `standard`, `watch`, `cover`, `favorite` |
| `person` | `standard`, `watch`, `map` |
| `screen` | `digital`, `analog`, `dial`, `flip` |
| `sensor` | `standard`, `watch`, `graph`, `meter` |
| `sun` | `standard`, `watch`, `sunpath` |
| `weather` | `standard`, `watch`, `forecast` |

Everything else shows its name and state, and opens a card of its own on a long press.

### Reading a screen first

Every screen also publishes what it shows, as `sensor.esp_screens_<device name>`: the state is the number of tiles, and the attributes hold `title`, the grid of its pages (`columns`, `rows`, `max_pages` and `max_tiles`), `pages` and `tiles` with `entity`, `name`, `page`, `row`, `column`, `slot`, `size`, `controls` and `display` per tile (and `to_page` for a `screen.page_<n>` tile), every copy of an entity on its own. The `column` is `left` or `right` on a two-column screen and a number counted from 1 on any other. Read that before moving things around, so you know what is already there and where.

Ordering a page means naming the tiles that are on it, in the order you want:

```yaml
actions:
  - event: esp_screens_order_tiles
    event_data:
      screen: living room
      page: 1
      entities: [light.kitchen, light.dining, vacuum.s8]
```

A tile from another page has to be moved there first (`esp_screens_move_tile` with `page`). Leave `page` out to order the whole screen: the entities you name come first, the rest keeps its order behind them.

### What comes back

ESP Screens answers every event with `esp_screens_tile_result`, carrying `ok`, the `screen`, the `entity`, the `page` and `slot` of the tile it placed, changed, moved or removed (not for an order) and, when it refused, an `error` that says why ("No screen called ...", "That spot is taken by ...", "This screen already has 48 tiles", "No page is empty; a full-page tile needs a page of its own"). The add-on log says the same. Nothing changes on a refused event.

### How to work

1. Read the screen's sensor, and Home Assistant's own entities for what the user names. Ask which screen when several could fit.
2. Say what you are going to do: which tile, which screen, which spot. A tile appears on a screen in someone's house, so wait for a yes before firing the event.
3. Fire the events one at a time and read `esp_screens_tile_result` (or the sensor) before the next one.
4. Sorting by how much something is used comes from Home Assistant itself (history or the logbook), not from the screen.

## All screens, or one: fire an event

ESP Screen Manager listens for two Home Assistant events and passes them on to every paired screen that is online, screens added later included, or only to the screens its `screen` names. Screens need firmware 0.2.31 or newer, and the app has to be running.

```yaml
actions:
  - event: esp_screens_show_alert
    event_data:
      title: "Mail!"
      subtitle: "There is post in the mailbox"
      icon: mailbox
      color: orange
      button_text: "OK"
      timeout: 0
      flash: true
```

`esp_screens_dismiss_alert` (no data, or only a `screen`) takes the alert off every screen, or off the screens it names. Every field of the event is optional: a missing or unusable value becomes empty text, `0` or off. Templates in `event_data` work as usual. For an alert right now, without an automation, fire the same event through Home Assistant's REST API (`POST /api/events/esp_screens_show_alert` with the fields as JSON; inside a Home Assistant app such as Claude Code that is `http://supervisor/core/api/events/esp_screens_show_alert` with `$SUPERVISOR_TOKEN` as the bearer token) or under Developer tools → Events. The ESP Screen Manager log tells how many screens got it.

## One screen: the event with `screen`, or its action

`screen` (app 0.2.133): Which screen gets the alert: its device name (such as kitchen-screen), the name Home Assistant shows, or a room, which reaches every screen in it. A list, such as [kitchen-screen, hallway], reaches several. Leave it out for every screen. A name that matches no screen sends nothing; the ESP Screen Manager log names the screens it knows. Only through the esp_screens_show_alert and esp_screens_dismiss_alert events. The part of a screen's action between `esphome.` and `_show_alert` works as is (`kitchen_screen`). Use the event with `screen` whenever one screen should get a `camera` picture or an `action`; the screen's own action cannot take those.

```yaml
actions:
  - event: esp_screens_show_alert
    event_data:
      screen: kitchen-screen
      title: "Someone is at the door"
      icon: doorbell
      color: orange
      camera: camera.front_door
```

A plain alert on one screen can also use its own action:

Every screen also has its own actions, `esphome.<device_name>_show_alert` and `esphome.<device_name>_dismiss_alert` (dashes in the device name become underscores). List Home Assistant's `esphome` actions to see which screens exist. These actions need all seven fields; send `""`, `0` or `false` for the ones you don't use.

```yaml
actions:
  - action: esphome.kitchen_screen_show_alert
    data:
      title: "Laundry is done"
      subtitle: ""
      icon: washing-machine
      color: green
      button_text: ""
      timeout: 600
      flash: false
```

## Fields

| Field | Type | Meaning | Limit |
|---|---|---|---|
| `title` | text | A single line at the top of the card; what doesn't fit gets an ellipsis. Empty becomes "Notification". | CYD and Hosyond 48 · Guition, Waveshare, Sunton, M5Stack Tab5, reTerminal D1001, CrowPanel, SenseCAP, Freenove and WT32 64 bytes |
| `subtitle` | text | Explanation under the title, across multiple lines; a line break is fine. Empty is fine. | CYD and Hosyond 160 · Guition, Waveshare, Sunton, M5Stack Tab5, reTerminal D1001, CrowPanel, SenseCAP, Freenove and WT32 240 bytes |
| `icon` | text | A name from the list, also as mdi:name or as a hex codepoint (F12E6). Unknown or empty gives the warning triangle. |  |
| `color` | text | One of the nine pastel colors of the tiles. Empty gives the white card. |  |
| `button_text` | text | The text on the button. Empty is "OK". | CYD and Hosyond 12 · Guition, Waveshare, Sunton, M5Stack Tab5, reTerminal D1001, CrowPanel, SenseCAP, Freenove and WT32 16 bytes |
| `timeout` | number | Seconds after which the card disappears on its own. 0 waits for the button, however long that takes. The button always closes it immediately, even with a timeout. | 0 to 86400 s |
| `flash` | on/off | On makes the backlight blink four times when the alert arrives; the screen then just stays on. |  |

The event for every screen takes one more field, `camera`: A camera or image entity. Every screen but the CYD, with firmware 0.2.57+, shows its picture of that moment on the card, in the proportions of the camera itself (above the words, or beside them on a wide, low screen); a tap on it opens the camera full screen. The CYD shows the alert without it. Only through the esp_screens_show_alert event. Example: `camera: camera.front_door`. Use a real `camera.*` or `image.*` entity from this Home Assistant (a doorbell integration usually has one); the per-screen actions have no such field, so for one screen add `screen`.

It also takes `action` (app 0.2.91): A Home Assistant action, such as script.open_gate or light.turn_off, performed once when the button is pressed on any screen. `data` gives its fields (entity_id, brightness, ...). A timeout or a new alert leaves it unperformed. Only through the esp_screens_show_alert event. Example: `action: script.open_gate`, or `action: light.turn_off` with `data: {entity_id: light.hall}`. Use an action Home Assistant lists; give `button_text` a word that says what the button does ("Open", "Turn off"). The per-screen actions have no such field either.

## Two buttons and button colors

Firmware 0.3.3 or newer draws a second button on the left of the first, for a choice such as Not now and Open, and gives either button a color of its own. The event takes these fields, all optional:

- `button_color`: The button in a color of its own: red, orange, yellow, green, mint, blue, purple, pink or gray, as a full key color with white words. Empty keeps the dark button.
- `button2_text`: A second button on the left of the first, for a choice such as Decline and Accept. Empty gives one button.
- `button2_color`: The second button in one of the same colors. Empty keeps the light button.
- `button2_action`: A Home Assistant action performed once when the second button is pressed on any screen, like `action` for the first. `button2_data` gives its fields. Only through the esp_screens_show_alert event.

```yaml
actions:
  - event: esp_screens_show_alert
    event_data:
      title: "Someone is at the door"
      icon: doorbell
      button_text: "Open"
      button_color: green
      action: script.open_gate
      button2_text: "Not now"
      button2_color: red
```

The first button is always on the right; which answer goes on which side is the user's choice. A screen with older firmware shows the alert with its first button only. One screen can also use its own action `esphome.<device_name>_show_alert_choice`: the seven fields of show_alert plus `button_color`, `button2_text` and `button2_color`, all required (send `""` for the ones you don't use). The second button ends the alert with `action: button2`.

Text limits are in bytes; an accented letter takes two. Keep the title short: a screen shows about twenty characters of it on one line and ends a longer title with an ellipsis. Put details in the subtitle.

## Colors

`color` takes one of `red` (Red), `orange` (Orange), `yellow` (Yellow), `green` (Green), `mint` (Mint), `blue` (Blue), `purple` (Purple), `pink` (Pink), `gray` (Gray). Empty or unknown gives the white card.

## Icons

`icon` takes one of the names below, exactly as written (`mdi:` in front works too). The firmware carries only these glyphs and shows the warning triangle (`alert-outline`) for any other name, so pick the closest name from this list rather than another Material Design icon.

Good for alerts: `doorbell`, `bell`, `bell-ring`, `alert-outline`, `alarm-light`, `lock`, `lock-open-variant`, `door-open`, `window-closed-variant`, `motion-sensor`, `cctv`, `smoke-detector`, `water-alert`, `fire`, `mailbox`, `car`, `account`, `account-group`, `washing-machine`, `robot-vacuum`, `timer-outline`, `check`.

- Lighting: `lightbulb` (Light bulb), `lightbulb-group` (Lights), `ceiling-light` (Ceiling light), `chandelier` (Chandelier), `lamp` (Table lamp), `floor-lamp` (Floor lamp), `desk-lamp` (Desk lamp), `wall-sconce-flat` (Wall light), `light-recessed` (Recessed light), `spotlight-beam` (Spotlight), `led-strip-variant` (LED strip), `outdoor-lamp` (Outdoor light)
- Rooms: `home` (House), `sofa` (Living room), `bed` (Bedroom), `silverware-fork-knife` (Dining room), `chef-hat` (Kitchen), `shower` (Shower), `bathtub` (Bathroom), `toilet` (Toilet), `desk` (Office), `garage` (Garage), `fireplace` (Fireplace)
- Climate: `thermometer` (Temperature), `thermostat` (Thermostat), `air-conditioner` (AC), `radiator` (Radiator), `heat-pump` (Heat pump), `fire` (Heating), `snowflake` (Cooling), `water-percent` (Humidity), `fan` (Fan), `ceiling-fan` (Ceiling fan), `air-purifier` (Air purifier), `molecule-co2` (CO₂)
- Weather: `weather-sunny` (Sun), `weather-partly-cloudy` (Partly cloudy), `weather-cloudy` (Cloudy), `weather-rainy` (Rain), `weather-snowy` (Snow), `weather-windy` (Wind), `weather-night` (Night), `weather-sunset-up` (Sunrise)
- Media and music: `music-note` (Music), `music` (Music notes), `playlist-music` (Playlist), `album` (Album), `record-player` (Record player), `spotify` (Spotify), `radio` (Radio), `podcast` (Podcast), `speaker` (Speaker), `speaker-multiple` (Speakers), `soundbar` (Soundbar), `headphones` (Headphones), `microphone` (Microphone), `piano` (Piano), `guitar-acoustic` (Guitar), `television` (TV), `projector` (Projector), `movie-open` (Movie), `cast` (Cast), `gamepad-variant` (Game console), `remote-tv` (Remote control)
- Security: `lock` (Lock), `lock-open-variant` (Lock open), `shield-home` (Alarm), `alarm-light` (Alarm light), `bell` (Bell), `doorbell` (Doorbell), `cctv` (Camera), `motion-sensor` (Motion sensor), `door-closed` (Door), `door-open` (Door open), `window-closed-variant` (Window), `smoke-detector` (Smoke detector), `water-alert` (Water leak)
- Appliances: `washing-machine` (Washing machine), `tumble-dryer` (Dryer), `dishwasher` (Dishwasher), `fridge` (Fridge), `stove` (Stove), `microwave` (Microwave), `toaster-oven` (Oven), `coffee-maker` (Coffee), `kettle` (Kettle), `robot-vacuum` (Robot vacuum), `robot-mower` (Robot mower), `printer-3d` (3D printer), `power-plug` (Plug), `power-socket-eu` (Socket), `laptop` (Laptop), `router-wireless` (Router)
- Energy: `flash` (Power), `solar-power` (Solar power), `solar-panel` (Solar panels), `home-battery` (Home battery), `battery-high` (Battery), `ev-station` (Charging station), `car-electric` (Electric car), `meter-electric` (Power meter), `meter-gas` (Gas meter), `water` (Water), `water-boiler` (Boiler), `gauge` (Meter)
- Window coverings: `window-shutter` (Shutter), `window-shutter-open` (Shutter open), `blinds` (Blinds), `blinds-open` (Blinds open), `roller-shade-closed` (Roller blind), `curtains` (Curtains), `curtains-closed` (Curtains closed), `awning-outline` (Awning)
- Garden and pets: `flower` (Flower), `tree` (Tree), `sprout` (Plant), `grass` (Lawn), `sprinkler` (Sprinkler), `pool` (Pool), `grill` (Barbecue), `mailbox` (Mailbox), `trash-can` (Trash), `recycle` (Recycling), `dog` (Dog), `cat` (Cat)
- People and travel: `account` (Person), `account-group` (Family), `account-child` (Child), `home-account` (Home), `sleep` (Sleeping), `run` (Exercising), `briefcase` (Work), `car` (Car), `bike` (Bike), `bus` (Bus), `train` (Train), `airplane` (Vacation), `map-marker` (Location)
- Other: `power` (On/off), `toggle-switch` (Switch), `gesture-tap-button` (Button), `play` (Start), `script-text` (Script), `palette` (Scene), `alarm` (Alarm clock), `clock-outline` (Clock), `timer-outline` (Timer), `calendar` (Calendar), `bell-ring` (Notification), `heart` (Favorite), `alert-outline` (Warning), `cog` (Settings), `broom` (Cleaning), `diabetes` (Diabetes)
- Also available: `alert-circle-outline`, `puzzle-outline`, `chevron-up`, `chevron-down`, `arrow-u-left-top`, `play-pause`, `volume-plus`, `volume-minus`, `volume-mute`, `check`, `pause`, `stop`, `skip-next`, `skip-previous`, `volume-high`, `volume-off`, `arrow-up`, `arrow-down`, `arrow-expand-horizontal`, `arrow-collapse-horizontal`, `home-map-marker`, `plus`, `minus`, `exit-to-app`, `power-standby`, `chevron-left`, `chevron-right`, `close`, `menu-down`, `map-marker-outline`, `arrow-left`, `sun-snowflake-variant`, `thermostat-auto`, `weather-fog`, `weather-hail`, `weather-lightning`, `weather-lightning-rainy`, `weather-pouring`, `weather-snowy-rainy`, `weather-sunset-down`, `dots-horizontal`, `arrow-oscillating`, `monitor`, `information-outline`, `restart`, `crosshairs`, `lightbulb-off`, `shuffle-variant`, `repeat`, `repeat-once`, `account-music`, `folder`, `calendar-blank`, `calendar-check`, `account-arrow-right`, `air-filter`, `air-humidifier`, `air-humidifier-off`, `alert-circle`, `angle-acute`, `arrow-bottom-left`, `arrow-bottom-right`, `arrow-down-box`, `arrow-left-right`, `arrow-right`, `arrow-split-vertical`, `arrow-top-left`, `arrow-top-right`, `arrow-up-box`, `audio-video`, `audio-video-off`, `battery`, `battery-10`, `battery-20`, `battery-30`, `battery-40`, `battery-50`, `battery-60`, `battery-70`, `battery-80`, `battery-90`, `battery-alert`, `battery-charging`, `battery-outline`, `battery-unknown`, `blinds-horizontal`, `blinds-horizontal-closed`, `bluetooth`, `bluetooth-connect`, `brightness-5`, `brightness-7`, `button-pointer`, `car-battery`, `car-coolant-level`, `cash`, `cast-connected`, `cast-off`, `check-circle`, `check-circle-outline`, `check-network-outline`, `checkbox-marked-circle`, `circle-slice-8`, `clock`, `clock-start`, `close-circle-outline`, `close-network-outline`, `compass-rose`, `crop-portrait`, `crosshairs-question`, `current-ac`, `database`, `ear-hearing`, `eye`, `eye-check`, `fan-off`, `format-list-bulleted`, `garage-open`, `gate`, `gate-open`, `home-outline`, `lan-connect`, `lan-disconnect`, `lightning-bolt`, `lock-alert`, `lock-clock`, `lock-open`, `molecule`, `molecule-co`, `motion-sensor-off`, `music-note-off`, `octagon`, `package`, `package-up`, `ph`, `pipe-valve`, `power-plug-off`, `progress-clock`, `projector-off`, `radioactive`, `ray-vertex`, `roller-shade`, `robot`, `robot-confused`, `robot-off`, `remote`, `remote-off`, `script-text-play`, `security`, `shield`, `shield-airplane`, `shield-lock`, `shield-moon`, `shield-off`, `shield-outline`, `sine-wave`, `smoke-detector-alert`, `smoke-detector-variant`, `smoke-detector-variant-alert`, `speaker-off`, `speaker-pause`, `speaker-play`, `speedometer`, `creation`, `palette-outline`, `playlist-play`, `play-speed`, `brightness-6`, `spoon-sugar`, `sprout-outline`, `square`, `square-outline`, `storage-tank`, `sun-wireless`, `television-off`, `television-pause`, `television-play`, `texture-box`, `thermometer-lines`, `toggle-switch-variant`, `toggle-switch-variant-off`, `transmission-tower`, `vibrate`, `water-boiler-off`, `water-off`, `water-opacity`, `weight`, `wifi`, `window-closed`, `window-open`, `baby-carriage`, `circle-medium`, `leaf`, `power-sleep`, `refresh-auto`, `rocket-launch`

## When an alert ends

Each screen fires `esphome.screen_alert` with `action`: `ok` (the button was pressed), `button2` (the second button was pressed), `timeout` (the timeout ran out), `replaced` (a new alert came over it), `remote` (dismiss_alert from Home Assistant). The event also carries `title`, `screen` (the device name) and `device_id`. To react to the button:

```yaml
  - wait_for_trigger:
      - trigger: event
        event_type: esphome.screen_alert
        event_data:
          action: ok
    timeout: "00:05:00"
```

## Writing the automation

1. Find the real trigger in Home Assistant, such as the mailbox sensor. Never invent an entity ID; ask when several entities could fit.
2. All screens: the `esp_screens_show_alert` event. One screen the user names: that screen's own action.
3. When the situation clears (mailbox emptied, door closed), fire `esp_screens_dismiss_alert` from the same automation.
4. Take the icon and color from the lists above.
5. Ask before sending a test alert: it lights up the screens around the house.

Example, with the user's own entity in place of `binary_sensor.mailbox`:

```yaml
alias: Mailbox alert on the screens
triggers:
  - trigger: state
    entity_id: binary_sensor.mailbox
    to: "on"
    id: mail
  - trigger: state
    entity_id: binary_sensor.mailbox
    to: "off"
    id: emptied
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: mail
        sequence:
          - event: esp_screens_show_alert
            event_data:
              title: "Mail!"
              subtitle: "There is post in the mailbox"
              icon: mailbox
              color: orange
              timeout: 0
              flash: true
      - conditions:
          - condition: trigger
            id: emptied
        sequence:
          - event: esp_screens_dismiss_alert
```

## Open a page on a screen

Every screen has the action `esphome.<device_name>_show_page` (firmware 0.2.87 or newer). It puts one page of the screen's tiles in front, the way a Go to page tile does when someone taps it: the screen wakes if it was in standby, an open card or the settings page closes, and that page is shown. An alert that is showing stays in front. `page` is the page number the editor shows, 1 for the first page; a number past the last page opens the last page. Read the screen first ([Reading a screen first](#reading-a-screen-first)) to see which page holds what.

```yaml
actions:
  - action: esphome.living_room_screen_show_page
    data:
      page: 4
```

Typical use: the page with a full-page player when a media player starts playing, or the page with a camera tile when the doorbell rings. Like a touch, it starts Back to page 1 counting from that moment, so the screen goes back to page 1 on its own time unless `switch.<screen>_back_to_page_1` is off; call the action again to keep the page up. Nothing is saved on the screen, so an automation may call it as often as it likes.

## Standby and brightness

Every screen has these entities in Home Assistant, on its ESPHome device. `<screen>` stands for the start Home Assistant gave the screen's entity IDs, the same as in `text.<screen>_tile_settings`; look them up rather than guessing.

| Entity | What it does |
|---|---|
| `button.<screen>_wake` | Lights the screen up to its normal brightness and counts the standby time from that moment; a screen that is already on only restarts that count. Firmware 0.2.45 or newer. Wake is not a touch: from firmware 0.2.56 an open card or a later page still goes back to page 1 on its own time, and a screen whose time ran out during standby wakes on page 1. |
| `button.<screen>_sleep` | Puts the screen in standby right away, also with Auto standby off, and closes an alert that is showing. It stays in standby until someone taps it, Wake is pressed or an alert arrives. Firmware 0.2.45 or newer. |
| `switch.<screen>_auto_standby` | On: the screen dims after the standby time without a touch. A screen that cannot go dark (the Waveshare 4.3-inch, the Waveshare 7-inch and the Waveshare 5-inch, app 0.2.106) has none of the standby and night entities in this table, nor Wake and Sleep: it is always on. Off: the screen wakes up and stays on, except after Sleep, which holds until Wake, a tap or an alert. Firmware 0.2.41 or newer. |
| `number.<screen>_standby_after` | Seconds without a touch before standby, 60 to 86400. |
| `number.<screen>_normal_brightness` | Brightness while in use, 5 to 100 %. |
| `number.<screen>_standby_brightness` | Brightness in standby, 0 to 100 %, at most the normal brightness. |
| `number.<screen>_night_brightness` | Brightness in standby during the night hours, 0 to 100 %. |
| `switch.<screen>_dark_mode` | On: the dark look, a black page with graphite cards and soft white text, for a screen beside a bed or in a dark room. Off: the light look. Firmware 0.2.54 or newer. |
| `switch.<screen>_night_mode` | Night mode: the night brightness between the two times below. Firmware 0.2.49 or newer, like every row below it. |
| `time.<screen>_night_starts`, `time.<screen>_night_ends` | The night hours; set them with `time.set_value`. |
| `switch.<screen>_back_to_page_1` | On: after `number.<screen>_back_to_page_1_after` seconds without a touch (30 to 3600) the screen closes a card and goes back to page 1. Pressing Wake, an alert or Auto standby don't count as a touch. |
| `switch.<screen>_back_to_page_1_on_standby` | On: going into standby also goes back to page 1. |
| `switch.<screen>_swipe_between_pages` | On: swipe between pages. |
| `switch.<screen>_page_buttons` | On: the Previous and Next bar under the tiles on a screen with more than one page. Off: no bar, the tiles take its room, and only swiping or Go to page tiles change the page. Firmware 0.2.69 or newer. |
| `switch.<screen>_show_home_button` | On: the Tessera logo at the far left of the top bar (a house before firmware 0.10.0); tapping it goes back to page 1. Off: the page title starts at the margin, as before. Firmware 0.2.100 or newer. |
| `select.<screen>_rotation` | `0°` or `180°`, a half turn that keeps the screen's grid; a square screen also `90°` and `270°`. |

The 12 or 24-hour clock, the language and how numbers are written are one choice for every screen, in ESP Screens under Settings → Language & region; no entity changes them (firmware 0.2.76 or newer; older firmware still has `switch.<screen>_24_hour_clock`).

Wake and Sleep are buttons: press them with the `button.press` action. They save nothing, so an automation may press them as often as it likes, on every motion too. To reach several screens at once, list their buttons under `entity_id`. Don't target an area or a device with `button.press`: that presses every other button there as well, the Wake and Sleep of the same screen included.

```yaml
alias: Screens wake on motion and sleep when the TV goes on
triggers:
  - trigger: state
    entity_id: binary_sensor.hallway_motion
    to: "on"
    id: motion
  - trigger: state
    entity_id: media_player.living_room_tv
    to: "on"
    id: tv
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: motion
        sequence:
          - action: button.press
            target:
              entity_id: button.hallway_screen_wake
      - conditions:
          - condition: trigger
            id: tv
        sequence:
          - action: button.press
            target:
              entity_id:
                - button.living_room_screen_sleep
                - button.kitchen_screen_sleep
```

These switches, numbers, times and the select are the screen's own settings, the same as on its settings page and in ESP Screens: a change made from Home Assistant shows there too and stays after a restart. Turning Auto standby on again counts the standby time from that moment. Every change is saved on the screen, so switch on changes that happen a few times a day (someone comes home, a light goes on, a window opens), never on every motion: press Wake for that.

To keep screens on while something is going on at home, turn Auto standby off when the situation starts and on when it ends, all from one automation. Example with placeholders for the user's own entities:

```yaml
alias: Keep the screens awake
mode: restart
triggers:
  - trigger: state
    entity_id:
      - person.alex
      - light.living_room
      - binary_sensor.bedroom_window
actions:
  - if:
      - condition: state
        entity_id: person.alex
        state: home
      - condition: or
        conditions:
          - condition: state
            entity_id: light.living_room
            state: "on"
          - condition: state
            entity_id: binary_sensor.bedroom_window
            state: "on"
    then:
      - action: switch.turn_off
        target:
          entity_id: switch.kitchen_screen_auto_standby
    else:
      - action: switch.turn_on
        target:
          entity_id: switch.kitchen_screen_auto_standby
```

Replace the person, light, window and screen with the real entity IDs (ask which screens when there are several), and leave out conditions the user did not ask for.

Dark mode follows the same pattern: switch it on and off from an automation, for example at bedtime and in the morning, or with the sun. It changes the colours only, never the tiles or the brightness; lower the brightness with the numbers above.

```yaml
alias: Bedroom screen dark at night
triggers:
  - trigger: time
    at: "21:30:00"
    id: night
  - trigger: time
    at: "07:00:00"
    id: day
actions:
  - if:
      - condition: trigger
        id: night
    then:
      - action: switch.turn_on
        target:
          entity_id: switch.bedroom_screen_dark_mode
    else:
      - action: switch.turn_off
        target:
          entity_id: switch.bedroom_screen_dark_mode
```

## The settings page on the screen itself

Firmware 0.2.44 or newer carries a settings page the user can open at the panel: hold the top bar (the strip with the screen's name and the clock) for about a second and a half, until the blue line along the top edge is full. A screen can also carry a tile for it: put the entity `screen.settings` on a screen like any other tile.

It holds Brightness (with Dark mode), Night, Screen (clock, going back to page 1, swiping, rotation) and This screen (name, address, firmware, whether Home Assistant is connected, and Restart). A change there is saved on the screen and shows up in ESP Screens within a second, exactly like a change made from Home Assistant.

You can open it for someone who is standing at the panel:

```yaml
actions:
  - action: esphome.kitchen_screen_open_settings
    data:
      page: 1
```

`page` 0 is the menu, 1 Brightness, 2 Night, 3 Screen, 4 This screen, and -1 closes the page and puts the screen back on page 1. Use it to walk someone through a setting ("I opened Brightness on the kitchen screen"), not to change something yourself: for that, use the entities above, which do the same thing without anyone at the panel.
