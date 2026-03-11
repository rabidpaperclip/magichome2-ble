# SurpLife BLE Protocol Map

Reverse-engineered from HCI snoop captures of the SurpLife (MagicHome2) app
communicating with YIQU BLE LED String Lights (Amazon B0FFSPTG67).

**Device:** E4:98:BB:31:B5:61
**GATT Service:** 0xFFFF
**Write Char:** 0xFF01 (handle 0x0017)
**Notify Char:** 0xFF02 (handle 0x0014, CCCD at 0x0015)

---

## Packet Framing

Every BLE write to handle 0x0017 follows this structure:

```
[seq_hi:1][seq_lo:1][0x80][0x00][pkt_len_hi:1][pkt_len_lo:1][payload...]
```

| Field | Bytes | Description |
|-------|-------|-------------|
| seq | 2 | Incrementing 16-bit sequence number |
| marker | 2 | Always `0x80 0x00` |
| pkt_len | 2 | Big-endian length of remaining payload |
| payload | N | Command-specific payload (see below) |

---

## Command Types

Three command families identified by their payload prefix:

| Prefix | Name | Purpose |
|--------|------|---------|
| `0a e1 21` | Scene/Effect | Static colors, animated effects, built-in presets |
| `0a ec 03` | Music Mode | Music-reactive lighting modes |
| `0a ec 04` | Music Enable | Activate music reactive mode |
| `0a ec 07` | Color Set | Set colors for current mode (used after music enable) |
| `e0 01 00` | Legacy Color | Direct HSB color set (from earlier capture session) |

---

## 1. Scene/Effect Command (`0a e1 21`)

Full payload structure:

```
0a e1 21 00 [brightness:1] [effect_id:1] [sub_mode:1] [flags:1] [byte8:1] [speed:1]
           [00 00 00 00 00 00] [num_colors:1] [color_entry:5]...
```

### Byte Map

| Offset | Field | Range | Description |
|--------|-------|-------|-------------|
| 0-2 | prefix | `0a e1 21` | Command identifier |
| 3 | padding | `0x00` | Always 0x00 |
| 4 | brightness | 0x01-0x64 | Brightness percentage (1-100). 0x64=100%, 0x01=1% |
| 5 | effect_id | 0x01-0x25 | Animation pattern type (see Effect ID Table) |
| 6 | sub_mode | 0x00-0x02 | Sub-mode variant. Usually 0x00, 0x02 for Champagne party |
| 7 | flags | 0x01/0x05 | Usually 0x01. Some effects use 0x05 (Quality stroke, some music) |
| 8 | byte8 | 0x03-0x64 | Purpose unclear. Common values: 0x64(100), 0x50(80), 0x03(3) |
| 9 | speed | 0x01-0x64 | Animation speed (1=slowest, 100=fastest). Confirmed via slider test |
| 10-15 | padding | zeros | Always `00 00 00 00 00 00` |
| 16 | num_colors | 1-8 | Number of color entries following |
| 17+ | colors | 5*N bytes | Color entries, 5 bytes each |

### Color Entry Format (5 bytes)

```
[hue:1][saturation:1][brightness:1][pad1:1][pad2:1]
```

| Field | Range | Description |
|-------|-------|-------------|
| hue | 0-255 | Hue (0=red, 30=orange, 60=yellow, 90=green, 120=cyan, 150=blue, 176=purple, ~228=pink/magenta) |
| saturation | 0-100 | Color saturation. 0=white, 100=full color |
| brightness | 0-100 | Per-color brightness. Usually 100 |
| pad1 | 0x00 | Always 0x00 |
| pad2 | 0x00 | Always 0x00 |

### Effect ID Table

Each effect_id is a reusable animation **pattern**. The same pattern is used by
different named effects with different color palettes.

| ID | Hex | Pattern Name | Used By |
|----|-----|-------------|---------|
| 1 | 0x01 | Rainbow cycle fast | Tab1 preset 11, Midsummer Festival |
| 2 | 0x02 | Slow fade/transition | Halloween2, Speed test effect |
| 4 | 0x04 | Flash/strobe | Tab1 preset 10, Beer Festival, Music Strobe |
| 7 | 0x07 | Water flow | Commerce: Rainbow water |
| 9 | 0x09 | (unnamed) | Tab4 music variant |
| 10 | 0x0a | Alternating blink | Christmas3, New Year, Music PhoneMic Sync |
| 11 | 0x0b | Pulse/breathe | Halloween1, Commerce: Fireworks fest, Quality stroke |
| 13 | 0x0d | Multi-pattern | Valentine's Day, Champagne party, Movie night |
| 14 | 0x0e | Wave/chase | Summer Wind, Children's Day, Easter |
| 15 | 0x0f | Sparkle/twinkle | Fantasy fireworks, Moonlight, Journey to planet, Music Gradient |
| 17 | 0x11 | Strobe alternating | Father's Day, Meteor shower, Music PhoneMic Async |
| 19 | 0x13 | Fade two-color | Tab1 preset 2, St. Patrick's Day |
| 20 | 0x14 | Cycle through colors | Tab1 preset 1, Christmas2, Commerce: Advertising, Birthday |
| 22 | 0x16 | Rainbow smooth | Tab1 preset 9, Thanksgiving, Lemon Festival |
| 25 | 0x19 | Color chase segments | Christmas1, Music PhoneMic Gradient |
| 26 | 0x1a | Two-color pulse | Tab1 preset 5, Easter eggs |
| 28 | 0x1c | Two-color swap | Tab1 preset 6, Candy cane |
| 29 | 0x1d | Gradient shift | Tab1 preset 3, Dynamic rhythm, Forest day, Pumpkin Festival |
| 32 | 0x20 | Smooth transition | Tab1 preset 8, Halloween3, Carnival, Music Synchronized |
| 33 | 0x21 | Multi-segment flow | Tab1 preset 4, Mother's Day, Puppet Festival, Music Jump |
| 34 | 0x22 | Async breathing | Music Asynchronous |
| 35 | 0x23 | (unnamed) | Tab4 DevMic Synchronized |
| 36 | 0x24 | (unnamed) | Tab4 DevMic Asynchronous |
| 37 | 0x25 | Rainbow chase | Music Background Flash |

### Named Effect Lookup (all captured)

| Effect Name | Effect ID | Speed | Colors (Hues) |
|------------|-----------|-------|---------------|
| Christmas1 | 0x19 | 80 | 0, 120, 0, 0, 30 |
| Christmas2 | 0x14 | 80 | 60, 135, 30, 11 |
| Christmas3 | 0x0a | 80 | 0,30,0,30,0,30,0,30 |
| Halloween1 | 0x0b | 80 | 0, 0, 0, 120 |
| Halloween2 | 0x02 | 80 | 30, 14 |
| Halloween3 | 0x20 | 80 | 120, 0, 120 |
| Valentine's Day | 0x0d | 80 | 0, 23, 135, 165 |
| Thanksgiving | 0x16 | 80 | 150, 90, 14 |
| Mother's Day | 0x21 | 80 | 60, 56, 0, 60, 56, 56 |
| Father's Day | 0x11 | 80 | 10,0,10,0,10,0,10,0 |
| New Year | 0x0a | 80 | 0,60,120,30,150,90,0 |
| Children's Day | 0x0e | 80 | 90, 60, 30 |
| Easter | 0x0e | 80 | 14, 0 |
| Birthday | 0x14 | 100 | 0, 0, 60, 30 |
| St. Patrick's Day | 0x13 | 80 | 1, 135 |
| Pumpkin Festival | 0x1d | 80 | 2, 135, 60, 60 |
| Puppet Festival | 0x21 | 78 | 176,176,174,174,176,176 |
| Easter eggs | 0x1a | 80 | 4, 16 |
| Candy cane | 0x1c | 80 | 8, 14 |
| Forest day | 0x1d | 80 | 5, 60, 30, 0 |
| Carnival | 0x20 | 80 | 0, 14, 5 |
| Lemon Festival | 0x16 | 80 | 0, 150, 120, 90, 60, 30 |
| Beer Festival | 0x04 | 80 | 0, 7, 0 |
| Midsummer Festival | 0x01 | 80 | 0, 150, 120, 90, 60, 30 |
| Meteor shower | 0x11 | 80 | 60, 30, 14, 90 |
| Fantasy fireworks | 0x0f | 80 | 14, 5 |
| Summer Wind | 0x0e | 80 | 120, 75, 15, 75, 120 |
| Moonlight | 0x0f | 80 | 120, 104, 90 |
| Journey to planet | 0x0f | 80 | 120, 20 |
| Dynamic rhythm | 0x1d | 80 | 60, 30 |
| Champagne party | 0x0d | 99 | 14 (sub_mode=0x02) |
| Movie night | 0x0d | 80 | 0, 150, 120, 90, 60, 30 |
| Advertising | 0x14 | 80 | 60, 30 |
| Fireworks festival | 0x0b | 80 | 0, 30, 0 |
| Rainbow water | 0x07 | 80 | 90, 0 |
| Quality stroke | 0x0b | 80 | 30 (flags=0x05) |

---

## 2. Music Mode Command (`0a ec 03`)

Sent after `0a ec 04` (music enable) to select a specific music-reactive mode.

```
0a ec 03 00 [brightness:1] [mode_id:1] 00 [brightness2:1] [num_colors:1] [color_entry:5]...
```

| Offset | Field | Range | Description |
|--------|-------|-------|-------------|
| 0-2 | prefix | `0a ec 03` | Music mode command |
| 3 | padding | `0x00` | Always 0x00 |
| 4 | brightness | 0x01-0x64 | Brightness (1-100) |
| 5 | mode_id | 0x01-0x06 | Music mode (see table) |
| 6 | padding | `0x00` | Always 0x00 |
| 7 | brightness2 | 0x01-0x64 | Second brightness (usually same as byte 4) |
| 8 | num_colors | 1-8 | Number of color entries |
| 9+ | colors | 5*N bytes | Same color entry format as scene command |

### Music Mode IDs

| ID | Name | Description |
|----|------|-------------|
| 1 | Synchronized | All LEDs pulse in sync with audio |
| 2 | Asynchronous | LEDs pulse independently with audio |
| 3 | Gradient | Smooth color gradient shifts with audio |
| 4 | Jump | Abrupt color jumps on beats |
| 5 | Strobe | Flash on beats |
| 6 | Background Flash | Background color with flash overlay |

### Music Source Selection

The app has three audio source tabs (Music, Phone Mic, Device Mic). Switching
between these tabs sends a scene command (`0a e1 21`) with a specific effect_id,
followed by `0a ec 04` and then `0a ec 03` with the mode. The source selection
appears to be handled app-side rather than device-side.

---

## 3. Music Enable (`0a ec 04`)

Single command to activate music-reactive mode:

```
0a ec 04
```

Just 3 bytes. Sent before `0a ec 03` music mode commands.

---

## 4. Color Set Command (`0a ec 07`)

Sets colors for the current active mode. Format:

```
0a ec 07 [zone:1] [brightness:1] [num_colors:1] [color_entry:5]...
```

| Offset | Field | Range | Description |
|--------|-------|-------|-------------|
| 0-2 | prefix | `0a ec 07` | Color set command |
| 3 | zone | 0x00/0x01 | Zone selector (0x00 typical) |
| 4 | brightness | 0x01-0x64 | Brightness (1-100) |
| 5 | num_colors | 1-7 | Number of color entries |
| 6+ | colors | 5*N bytes | Color entries (same format) |

---

## 5. Legacy Color Command (`e0 01 00`)

Direct solid-color set from the earlier capture session (color wheel, presets).

### Set Color (HSB)
```
e0 01 00 c1 [H:1] [S:1] [B:1] 00 00 00 00 14 00 00
```
- H: Hue 0-255
- S: Saturation 0-100
- B: Brightness 0-100
- Total: 14 bytes

### Power Off Zone 1
```
e0 01 00 24 00 00 00 00 00 00 00 00 00 00
```

### Power Off Zone 2
```
e0 01 00 23 00 00 00 00 00 00 00 00 00 00
```

**Note:** Both zones must be commanded. Zone 0x24 = zone 1, zone 0x23 = zone 2.

---

## Speed Parameter

Confirmed via captured slider interactions:

| Hex | Decimal | Description |
|-----|---------|-------------|
| 0x01 | 1 | Minimum speed (slowest) |
| 0x17 | 23 | Low speed |
| 0x32 | 50 | Medium speed (default for many effects) |
| 0x4d | 77 | High speed |
| 0x50 | 80 | Default for most built-in effects |
| 0x64 | 100 | Maximum speed (fastest) |

Speed is at byte offset 9 in the scene command payload.

---

## Brightness Parameter

Confirmed via captured slider interactions:

| Hex | Decimal | Description |
|-----|---------|-------------|
| 0x01 | 1 | Minimum brightness (barely visible) |
| 0x64 | 100 | Maximum brightness (full) |

Brightness is at byte offset 4 in the scene command payload.

When brightness changes, the entire scene command is re-sent with only byte 4 changed.

---

## Hue Color Mapping

| Hue Value | Approximate Color |
|-----------|-------------------|
| 0 | Red |
| 5-14 | Red-Orange |
| 15-23 | Orange |
| 30 | Yellow-Orange |
| 56-60 | Yellow-Green |
| 75-90 | Green |
| 104-120 | Cyan/Teal |
| 135 | Blue |
| 150 | Blue-Violet |
| 165-176 | Purple |
| 228 | Pink/Magenta |

Hue range is 0-255, mapping to 0-360 degrees (multiply by ~1.41 to get degrees).

---

## Capture Methodology

1. Enabled HCI snoop logging on Android phone (Developer Options)
2. Toggled Bluetooth off/on for clean log
3. Connected SurpLife app to device E4:98:BB:31:B5:61
4. Exercised all features with 5-second gaps between each:
   - Tab 1: Color wheel, color presets, RGB sliders, 12 effect presets, brightness slider
   - Tab 2: All 5 categories (Favorites, Festival, View, Atmosphere, Commerce) with ~30 named effects
   - Tab 4: All 6 music modes across 3 audio sources (Music, Phone Mic, Device Mic)
   - Speed slider: min(1) through max(100)
   - Brightness slider: min(1%) and max(100%)
5. Pulled HCI log via `adb bugreport` (Samsung requires bugreport extraction)
6. Parsed btsnoop format with custom Python script, filtering ATT Write Commands to handle 0x0017

---

## Files

| File | Purpose |
|------|---------|
| `surplife_ble.py` | Standalone Python BLE controller (bleak) |
| `decklights.yaml` | ESPHome BLE client config for ESP32-C6 |
| `parse_btsnoop.py` | btsnoop HCI log parser |
| `analyze_protocol.py` | Protocol analysis/decode script |
| `btsnoop_hci.log` | Current session HCI capture |
| `btsnoop_hci.log.last` | Previous session HCI capture |
| `protocol_map.md` | This file |
