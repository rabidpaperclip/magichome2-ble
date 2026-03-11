# Deck Lights — Effect Reference

Quick reference for all effects available in the "Deck Effect" selector in Home Assistant.

## How It Works

Each effect combines an **animation pattern** (effect_id) with a **color palette**.
The same pattern can look completely different with different colors.

- **Brightness**: Controlled by the Deck Lights brightness slider (1-100%)
- **Speed**: Controlled by the Deck Speed slider (1=slowest, 100=fastest, default 80)
- **Solid Color**: Returns to the color currently set on the Deck Lights color wheel

---

## Effects by Category

### Holiday

| Effect | Animation | Colors | Description |
|--------|-----------|--------|-------------|
| Christmas1 | Color chase segments | Red, Cyan, Red, Red, Orange | Chasing segments in Christmas colors |
| Christmas2 | Cycle through colors | Yellow-Green, Blue, Orange, Red-Orange | Rotating holiday color cycle |
| Christmas3 | Alternating blink | Red, Orange (alternating + White) | Blinking red/orange/white pattern |
| Halloween1 | Pulse/breathe | Red, Red, Red, Cyan | Breathing pulse in dark reds |
| Halloween2 | Slow fade | Orange, Red-Orange | Slow fade between warm/spooky tones |
| Halloween3 | Smooth transition | Cyan, Red, Cyan | Smooth shifts in eerie colors |
| Valentine's Day | Multi-pattern | Red, Orange, Blue, Purple | Mixed romantic color patterns |
| Thanksgiving | Rainbow smooth | Blue-Violet, Green, Red-Orange | Smooth autumn color gradient |
| Mother's Day | Multi-segment flow | Yellow-Green, Yellow (x4) | Flowing warm yellow-green segments |
| Father's Day | Strobe alternating | Red-Orange, Red (alternating x7) | Alternating warm strobes |
| New Year | Alternating blink | Red, Yellow-Green, Cyan, Orange, Blue-Violet, Green, White | Full rainbow celebration blink |
| Children's Day | Wave/chase | Green, Yellow-Green, Orange | Chasing bright playful colors |
| Easter | Wave/chase | Red-Orange, Red | Gentle pastel-ish chase |
| Birthday | Cycle through colors | Red, Red, Yellow-Green, Orange | Festive rotating colors |
| St. Patrick's Day | Fade two-color | Red, Blue | Two-color fade (captured from app) |

### Nature / Atmosphere

| Effect | Animation | Colors | Description |
|--------|-----------|--------|-------------|
| Meteor Shower | Strobe alternating | Yellow-Green, Orange, Red-Orange, Green | Falling meteor-like streaks |
| Fantasy Fireworks | Sparkle/twinkle | Red-Orange, Red | Twinkling warm sparkles |
| Summer Wind | Wave/chase | Cyan, Green-ish, Orange-ish, Green-ish, Cyan | Flowing breeze effect |
| Moonlight | Sparkle/twinkle | Cyan, Teal, Green | Soft cool moonlit twinkle |
| Dynamic Rhythm | Gradient shift | Yellow-Green, Orange | Pulsing warm gradient |
| Champagne Party | Multi-pattern | Red-Orange (single) | Bubbly warm single-color pattern |
| Movie Night | Multi-pattern | Red, Blue-Violet, Cyan, Green, Yellow-Green, Orange | Full spectrum theater ambiance |

### Rainbow / Generic

| Effect | Animation | Colors | Description |
|--------|-----------|--------|-------------|
| Rainbow Cycle | Rainbow cycle fast | Red, Blue-Violet, Cyan, Green, Yellow-Green, Orange | Fast full-spectrum rainbow |
| Rainbow Smooth | Rainbow smooth | Red, Yellow-Green, Cyan, Orange, Blue-Violet, Green, White | Slow smooth rainbow gradient |
| Color Chase | Color chase segments | Red, Yellow-Green, Cyan, Orange, Blue-Violet, Green, White | Chasing rainbow segments |
| Two-Color Pulse | Two-color pulse | Red, Blue | Pulsing between two colors |
| Gradient Shift | Gradient shift | Red, Yellow-Green, Cyan, Blue-Violet | Shifting 4-color gradient |
| Smooth Transition | Smooth transition | Red, Blue-Violet, Cyan, Green, Yellow-Green, Orange | Smooth 6-color transitions |
| Strobe Flash | Flash/strobe | Red, Yellow-Green, Cyan | Fast 3-color strobe |

---

## Animation Patterns Reference

The effect_id determines the animation behavior. Multiple named effects share the same pattern.

| ID | Pattern | Visual |
|----|---------|--------|
| 0x01 | Rainbow cycle fast | Rapid full-spectrum rotation |
| 0x02 | Slow fade/transition | Gentle fade between colors |
| 0x04 | Flash/strobe | Sharp on/off flashing |
| 0x07 | Water flow | Flowing liquid-like movement |
| 0x0a | Alternating blink | LEDs blink in alternating groups |
| 0x0b | Pulse/breathe | Smooth brightness breathing |
| 0x0d | Multi-pattern | Complex multi-segment patterns |
| 0x0e | Wave/chase | Colors chase along the string |
| 0x0f | Sparkle/twinkle | Random twinkling points |
| 0x11 | Strobe alternating | Strobe with alternating colors |
| 0x13 | Fade two-color | Smooth fade between two colors |
| 0x14 | Cycle through colors | Step through color list |
| 0x16 | Rainbow smooth | Slow smooth rainbow gradient |
| 0x19 | Color chase segments | Colored segments chasing |
| 0x1a | Two-color pulse | Pulse between two colors |
| 0x1c | Two-color swap | Swap between two colors |
| 0x1d | Gradient shift | Gradual color gradient movement |
| 0x20 | Smooth transition | Very smooth blending transitions |
| 0x21 | Multi-segment flow | Multiple segments flowing |

---

## Device Hue Reference

The device uses a **non-linear** 0-255 hue scale (not standard HSV):

| Device Hue | Color | Standard HSV° |
|-----------|-------|---------------|
| 0 | Red | 0° |
| 14 | Red-Orange | ~19° |
| 23 | Orange | ~31° |
| 30 | Yellow-Orange | ~40° |
| 60 | Yellow-Green | ~80° |
| 90 | Green | 120° |
| 104 | Teal | ~139° |
| 120 | Cyan | ~160° |
| 135 | Blue | 240° |
| 150 | Blue-Violet | ~255° |
| 176 | Purple | ~281° |
| 228 | Pink/Magenta | ~333° |

The green-to-blue range (90-135) is compressed compared to standard HSV.
The ESPHome config handles this conversion automatically in `sync_light_to_device`.
