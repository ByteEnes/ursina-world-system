# Ursina WorldSystem

A lightweight, single-file **3D World, Atmosphere, Procedural Planet & Solar System Simulation Plugin** for the **Ursina Game Engine** (Python).

It seamlessly transitions from a detailed surface environment (a modern villa with dynamic lighting, seasons, and wind physics) out into Earth's orbit and deep space, featuring procedurally textured planets, moons, rings, and orbital mechanics.

## Key Features
- **Seamless Multi-Scale Zoom (`0m` to `1498m`):** Smoothly zoom out from a surface villa to Earth's curvature, low-Earth orbit satellites, and the full Solar System.
- **Procedural Planet & Earth Textures:** Generates continent maps, polar ice caps, cratered moons, gas giant bands, and storm spots on the fly using `Pillow`.
- **Dynamic Day/Night & 4 Seasons:** Automatic sunlight rotation, seasonal terrain/foliage color shifts (`Spring`, `Summer`, `Autumn`, `Winter`), night-blooming windows, street lamps, and fireflies.
- **Wind & Weather Simulation:** Includes `clear`, `rain`, `snow`, `fog`, and `storm` (with lightning flashes) presets driven by a dynamic wind vector.
- **High-Performance Rendering:** Uses single-mesh point clouds for starfields and single-mesh line loops for planetary orbits to maintain high FPS.
- **JSON State Persistence:** Save and load the current day, time, season, and weather state anytime.

## Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/ByteEnes/ursina-world-system
   cd ursina-world-system
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Quick Start
Run the built-in interactive showcase directly:
```bash
python ursina_world_sys.py
```

Or import `WorldSystem` into your own Ursina project:
```python
from ursina import Ursina
from ursina_world_sys import WorldSystem

app = Ursina()
world = WorldSystem(day_duration=45, start_hour=7.0)

# Trigger a custom callback at 19:00
world.register_event(19, lambda day, hour: print(f"Day {day}: Night has fallen!"))

app.run()
```

## Demo Controls
- **`Mouse Scroll`**: Seamless zoom (`Villa & Garden` -> `Planet Earth` -> `Orbit` -> `Solar System`)
- **`SPACE`**: Pause / Resume simulation time
- **`+` / `-`**: Increase / Decrease simulation speed
- **`T`**: Skip forward 2 hours
- **`M`**: Cycle seasons (`Spring`, `Summer`, `Autumn`, `Winter`)
- **`F5` / `F9`**: Save / Load world state (`world_state.json`)

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
