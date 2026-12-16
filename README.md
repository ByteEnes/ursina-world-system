# Ursina WorldSystem

A lightweight, single-file **Day/Night Cycle, Dynamic Weather, and Time Event System** plugin for the **Ursina Game Engine** (Python).

## Features
- **Smooth Day/Night Cycle:** Automatic sky color transitions, directional sunlight rotation, ambient lighting, moon, and dynamic stars.
- **Dynamic Weather System:** Built-in `clear`, `rain`, `fog`, and `storm` (with lightning flashes) presets using object pooling for high performance.
- **Time Event Triggers:** Register custom Python callbacks for specific in-game hours.
- **Zero External Assets Required:** Works out of the box with built-in Ursina primitives.

## Installation
1. Clone the repository:
   ```bash
   git clone https://github.com
   cd ursina-world-system
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Quick Start
Run the built-in interactive demo directly:
```bash
python ursina_world_sys.py
```

Or import `WorldSystem` into your own Ursina project:
```python
from ursina import Ursina
from ursina_world_sys import WorldSystem

app = Ursina()
world = WorldSystem(day_duration=60, start_hour=8.0)

# Trigger a custom event at 19:00
world.register_event(19, lambda day, hour: print(f"Day {day}: Night has fallen!"))

app.run()
```

## Demo Controls
- **`SPACE`**: Pause / Resume time
- **`+` / `-`**: Increase / Decrease time speed
- **`T`**: Skip forward 2 hours
- **`1` - `4`**: Switch weather (`1`: Clear, `2`: Rain, `3`: Fog, `4`: Storm)

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
