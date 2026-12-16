import random
from ursina import (
    Ursina, Entity, DirectionalLight, AmbientLight, Sky, Text,
    EditorCamera, color, time, lerp, scene, window
)

def rgb(r, g, b, a=255):
    return color.rgba(r / 255.0, g / 255.0, b / 255.0, a / 255.0)

class WeatherSystem(Entity):
    def __init__(self, max_raindrops=120, **kwargs):
        super().__init__(**kwargs)
        self.weather_types = ["clear", "rain", "fog", "storm"]
        self.current_weather = "clear"
        self.raindrops = []
        self.lightning_timer = 0.0

        for _ in range(max_raindrops):
            drop = Entity(
                model="cube",
                scale=(0.03, 0.4, 0.03),
                color=rgb(150, 180, 255, 160),
                position=(random.uniform(-25, 25), random.uniform(5, 25), random.uniform(-25, 25)),
                enabled=False
            )
            self.raindrops.append(drop)

    def set_weather(self, weather_name):
        if weather_name not in self.weather_types:
            return
        self.current_weather = weather_name
        is_raining = weather_name in ["rain", "storm"]

        for drop in self.raindrops:
            drop.enabled = is_raining

        if weather_name == "fog":
            scene.fog_density = 0.04
            scene.fog_color = rgb(180, 185, 190)
        elif weather_name == "storm":
            scene.fog_density = 0.03
            scene.fog_color = rgb(40, 45, 55)
        elif weather_name == "rain":
            scene.fog_density = 0.015
            scene.fog_color = rgb(100, 110, 125)
        else:
            scene.fog_density = 0.0001
            scene.fog_color = rgb(110, 190, 255)

    def update(self):
        if self.current_weather in ["rain", "storm"]:
            speed = 28 if self.current_weather == "storm" else 18
            for drop in self.raindrops:
                drop.y -= speed * time.dt
                if drop.y < 0:
                    drop.y = random.uniform(15, 25)
                    drop.x = random.uniform(-25, 25)
                    drop.z = random.uniform(-25, 25)

        if self.current_weather == "storm":
            self.lightning_timer -= time.dt
            if self.lightning_timer <= 0:
                self.lightning_timer = random.uniform(3.0, 8.0)
                scene.fog_color = color.white
            else:
                scene.fog_color = lerp(scene.fog_color, rgb(40, 45, 55), time.dt * 8)

class WorldSystem(Entity):
    def __init__(self, day_duration=40, start_hour=7.0, **kwargs):
        super().__init__(**kwargs)
        self.day_duration = day_duration
        self.current_hour = start_hour
        self.day_count = 1
        self.time_scale = 1.0
        self.paused = False
        self.events = {}

        self.sky = Sky(texture=None)
        self.sun = DirectionalLight()
        self.ambient = AmbientLight(color=rgb(100, 100, 100, 120))

        self.moon = Entity(model="sphere", scale=3, color=rgb(230, 230, 210), position=(0, 35, 55), unlit=True)
        self.stars = [
            Entity(
                model="sphere",
                scale=0.18,
                color=color.white,
                position=(random.uniform(-70, 70), random.uniform(25, 65), random.uniform(-70, 70)),
                unlit=True,
                enabled=False
            ) for _ in range(70)
        ]

        self.weather = WeatherSystem()
        self.weather.set_weather("clear")

    def register_event(self, hour_int, callback):
        self.events.setdefault(hour_int, []).append(callback)

    def skip_hours(self, hours):
        total = self.current_hour + hours
        self.day_count += int(total // 24)
        self.current_hour = total % 24.0
        self._update_environment()

    def update(self):
        if self.paused:
            return

        prev_hour_int = int(self.current_hour)
        self.current_hour += time.dt * (24.0 / self.day_duration) * self.time_scale

        if self.current_hour >= 24.0:
            self.current_hour -= 24.0
            self.day_count += 1

        new_hour_int = int(self.current_hour)
        if new_hour_int != prev_hour_int and new_hour_int in self.events:
            for func in self.events[new_hour_int]:
                func(self.day_count, new_hour_int)

        self._update_environment()

    def _update_environment(self):
        self.sun.rotation_x = ((self.current_hour - 6.0) / 24.0) * 360.0

        is_night = self.current_hour < 6.0 or self.current_hour > 18.0
        self.moon.enabled = is_night
        for star in self.stars:
            star.enabled = is_night and self.weather.current_weather == "clear"

        if 6.0 <= self.current_hour <= 18.0:
            progress = 1.0 - abs(self.current_hour - 12.0) / 6.0
            base_sky = lerp(rgb(255, 140, 60), rgb(110, 190, 255), progress)
            light_power = lerp(0.4, 1.0, progress)
        else:
            base_sky = rgb(12, 16, 38)
            light_power = 0.2

        if self.weather.current_weather != "clear":
            base_sky = lerp(base_sky, rgb(70, 75, 85), 0.65)
            light_power *= 0.5

        self.sky.color = base_sky
        self.sun.color = color.white * light_power
        self.ambient.color = color.rgba(0.5, 0.55, 0.65, light_power)

    def get_time_period(self):
        h = self.current_hour
        if 5 <= h < 12:
            return "Sabah"
        elif 12 <= h < 17:
            return "Öğleden Sonra"
        elif 17 <= h < 20:
            return "Akşam"
        return "Gece"

    def get_status_text(self):
        h = int(self.current_hour)
        m = int((self.current_hour - h) * 60)
        durum = "DURAKLATILDI" if self.paused else f"{self.time_scale}x"
        return (
            f"Gün {self.day_count} | {h:02d}:{m:02d} ({self.get_time_period()})\n"
            f"Hava: {self.weather.current_weather.upper()} | Hız: {durum}"
        )

if __name__ == "__main__":
    app = Ursina()
    window.title = "Ursina WorldSystem"

    ground = Entity(model="plane", scale=50, texture="white_cube", texture_scale=(50, 50), color=rgb(60, 140, 70))
    house = Entity(model="cube", scale=(4, 3, 4), y=1.5, color=rgb(200, 180, 150))

    world = WorldSystem(day_duration=40, start_hour=7.0)
    world.register_event(19, lambda gun, saat: print(f"[OLAY] Gün {gun}, saat {saat}:00 - Gece çöküyor!"))

    info_ui = Text(text="", position=(-0.85, 0.45), scale=1.2)
    help_ui = Text(
        text="[SPACE] Duraklat | [+] / [-] Hız | [T] +2 Saat | [1-4] Hava Durumu",
        position=(-0.85, -0.45),
        scale=1.0,
        color=color.yellow
    )

    def input(key):
        if key == "space":
            world.paused = not world.paused
        elif key == "+" or key == "=":
            world.time_scale = min(10.0, world.time_scale + 1.0)
        elif key == "-":
            world.time_scale = max(1.0, world.time_scale - 1.0)
        elif key == "t":
            world.skip_hours(2)
        elif key == "1":
            world.weather.set_weather("clear")
        elif key == "2":
            world.weather.set_weather("rain")
        elif key == "3":
            world.weather.set_weather("fog")
        elif key == "4":
            world.weather.set_weather("storm")

    def update():
        info_ui.text = world.get_status_text()

    EditorCamera()
    app.run()
