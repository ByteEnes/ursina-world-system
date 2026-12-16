import json
import math
import random
from PIL import Image, ImageDraw, ImageFilter
from ursina import (
    Ursina, Entity, DirectionalLight, AmbientLight, Sky, Text, Mesh, Texture,
    EditorCamera, color, time, lerp, scene, window, Vec3, camera
)

def rgb(r, g, b, a=255):
    return color.rgba(r / 255.0, g / 255.0, b / 255.0, a / 255.0)

def smoothstep(edge0, edge1, x):
    if edge1 == edge0:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)

class WindSystem:
    def __init__(self, base_speed=2.0):
        self.direction = Vec3(1, 0, 0.3).normalized()
        self.speed = base_speed
        self.target_speed = base_speed
        self.gust_timer = 0.0

    def update(self, dt, weather_type):
        self.gust_timer -= dt
        if self.gust_timer <= 0:
            self.gust_timer = random.uniform(4.0, 9.0)
            angle = random.uniform(0, math.tau)
            self.direction = Vec3(math.cos(angle), 0, math.sin(angle)).normalized()
            mult = 3.2 if weather_type == "storm" else (1.7 if weather_type in ["rain", "snow"] else 1.0)
            self.target_speed = random.uniform(1.2, 4.0) * mult
        self.speed = lerp(self.speed, self.target_speed, dt * 1.5)

    def get_vector(self):
        return self.direction * self.speed

class WeatherSystem(Entity):
    def __init__(self, wind: WindSystem, max_particles=75, cloud_count=12, **kwargs):
        super().__init__(**kwargs)
        self.wind = wind
        self.weather_types = ["clear", "rain", "snow", "fog", "storm"]
        self.current_weather = "clear"
        self.lightning_timer = 0.0
        self.cam_dist = 15.0

        self.particles = [
            Entity(
                model="cube",
                scale=(0.03, 0.45, 0.03),
                color=rgb(150, 180, 255, 165),
                position=(random.uniform(-30, 30), random.uniform(5, 25), random.uniform(-30, 30)),
                unlit=True,
                enabled=False
            ) for _ in range(max_particles)
        ]

        self.clouds = [
            Entity(
                model="cube",
                scale=(random.uniform(10, 18), random.uniform(1.3, 2.4), random.uniform(8, 14)),
                color=rgb(245, 245, 250, 200),
                position=(random.uniform(-80, 80), random.uniform(28, 38), random.uniform(-80, 80)),
                unlit=True
            ) for _ in range(cloud_count)
        ]

    def set_weather(self, weather_name):
        if weather_name not in self.weather_types:
            return
        self.current_weather = weather_name
        is_snow = (weather_name == "snow")
        for p in self.particles:
            p.model = "sphere" if is_snow else "cube"
            p.scale = (0.13, 0.13, 0.13) if is_snow else (0.03, 0.45, 0.03)
            p.color = rgb(250, 250, 255, 220) if is_snow else rgb(150, 185, 255, 165)

    def update(self):
        wind_vec = self.wind.get_vector()
        cloud_vis = 1.0 - smoothstep(65.0, 130.0, self.cam_dist)
        base_c = (245, 245, 250) if self.current_weather == "clear" else (110, 115, 125)

        for c in self.clouds:
            c.enabled = cloud_vis > 0.03
            if c.enabled:
                c.position += wind_vec * time.dt * 0.6
                c.color = color.rgba(base_c[0]/255, base_c[1]/255, base_c[2]/255, 0.8 * cloud_vis)
                if c.x > 85: c.x = -85
                elif c.x < -85: c.x = 85
                if c.z > 85: c.z = -85
                elif c.z < -85: c.z = 85

        is_precip = (self.current_weather in ["rain", "storm", "snow"]) and (self.cam_dist < 60.0)
        fall_speed = 28 if self.current_weather == "storm" else (6.0 if self.current_weather == "snow" else 18)

        for p in self.particles:
            p.enabled = is_precip
            if is_precip:
                p.y -= fall_speed * time.dt
                p.position += wind_vec * time.dt * 0.8
                if p.y < 0:
                    p.y = random.uniform(18, 26)
                    p.x = random.uniform(-30, 30)
                    p.z = random.uniform(-30, 30)

        atm_keep = 1.0 - smoothstep(45.0, 120.0, self.cam_dist)
        if self.current_weather == "fog":
            scene.fog_density = max(0.00001, 0.04 * atm_keep)
            scene.fog_color = rgb(180, 185, 190)
        elif self.current_weather == "storm":
            scene.fog_density = max(0.00001, 0.03 * atm_keep)
            self.lightning_timer -= time.dt
            if self.lightning_timer <= 0 and atm_keep > 0.3:
                self.lightning_timer = random.uniform(3.5, 8.5)
                scene.fog_color = color.white
            else:
                scene.fog_color = lerp(scene.fog_color, rgb(35, 40, 50), time.dt * 8)
        elif self.current_weather == "rain":
            scene.fog_density = max(0.00001, 0.015 * atm_keep)
            scene.fog_color = rgb(95, 105, 120)
        elif self.current_weather == "snow":
            scene.fog_density = max(0.00001, 0.02 * atm_keep)
            scene.fog_color = rgb(210, 220, 235)
        else:
            scene.fog_density = 0.00001
def create_planet_texture(name):
    w, h = 256, 128
    img = Image.new("RGB", (w, h))
    px = img.load()
    rng = random.Random(hash(name) & 0xFFFF)

    # Enlem bazlı temel atmosfer/yüzey şeritleri
    for y in range(h):
        v = y / (h - 1)  # 0 (Kuzey) -> 1 (Güney)
        lat = abs(v - 0.5) * 2.0  # 0 (Ekvator) -> 1 (Kutup)
        band_wave = math.sin(v * math.pi * 14) * 0.5 + math.sin(v * math.pi * 29 + 1.2) * 0.3

        if name == "Jupiter":
            r = int(205 + band_wave * 32 - lat * 35)
            g = int(165 + band_wave * 28 - lat * 30)
            b = int(125 + band_wave * 18 - lat * 20)
        elif name == "Saturn":
            r = int(225 + band_wave * 18 - lat * 25)
            g = int(198 + band_wave * 16 - lat * 22)
            b = int(142 + band_wave * 12 - lat * 18)
        elif name == "Venus":
            swirl = math.sin(v * math.pi * 8) * 18
            r, g, b = int(230 + swirl), int(182 + swirl * 0.8), int(95 + swirl * 0.4)
        elif name == "Mars":
            r, g, b = int(195 - lat * 25), int(78 - lat * 15), int(48 - lat * 10)
            if lat > 0.84:  # Kutup buzulları
                r, g, b = 242, 245, 250
        elif name == "Mercury":
            base = int(145 - lat * 20)
            r, g, b = base, base - 4, base - 8
        elif name == "Uranus":
            r = int(125 + band_wave * 10)
            g = int(215 + band_wave * 12)
            b = int(232 + band_wave * 10)
        else:  # Neptune
            r = int(42 + band_wave * 12)
            g = int(85 + band_wave * 18)
            b = int(215 + band_wave * 25)

        for x in range(w):
            turb = math.sin((x / w) * math.tau * 3 + v * 12) * 8
            px[x, y] = (
                max(0, min(255, int(r + turb))),
                max(0, min(255, int(g + turb))),
                max(0, min(255, int(b + turb)))
            )

    draw = ImageDraw.Draw(img)

    # Gezegene özel yüzey detayları (Kraterler, Fırtınalar, Kanyonlar)
    if name in ["Mercury", "Mars"]:
        for _ in range(55):
            cx, cy = rng.randint(0, w - 1), rng.randint(12, h - 12)
            cr = rng.randint(2, 9)
            dark = (95, 90, 86) if name == "Mercury" else (135, 45, 30)
            light = (175, 170, 165) if name == "Mercury" else (225, 105, 70)
            draw.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=dark, outline=light)
        if name == "Mars":
            # Valles Marineris dev kanyonu
            draw.line([(70, 66), (145, 72)], fill=(110, 32, 22), width=4)

    elif name == "Jupiter":
        # Büyük Kırmızı Leke ve beyaz fırtına oval halkaları
        draw.ellipse((148, 72, 182, 90), fill=(192, 68, 42), outline=(235, 145, 105))
        for _ in range(18):
            sx, sy = rng.randint(0, w - 10), rng.randint(20, h - 20)
            draw.ellipse((sx, sy, sx + rng.randint(8, 18), sy + 3), fill=(242, 228, 205))

    elif name == "Neptune":
        # Büyük Karanlık Leke ve yüksek beyaz metan bulutları
        draw.ellipse((95, 68, 124, 84), fill=(22, 42, 135), outline=(75, 125, 245))
        for _ in range(10):
            sx, sy = rng.randint(0, w - 20), rng.randint(25, h - 25)
            draw.line([(sx, sy), (sx + 18, sy)], fill=(180, 215, 255), width=2)

    img = img.filter(ImageFilter.SMOOTH_MORE)
    return Texture(img)

def create_ring_mesh(inner_r, outer_r, segments=72):
    verts, uvs, tris = [], [], []
    for i in range(segments + 1):
        ang = (i / segments) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        verts.append(Vec3(ca * inner_r, 0, sa * inner_r))
        verts.append(Vec3(ca * outer_r, 0, sa * outer_r))
        uvs.append((0.0, i / segments))
        uvs.append((1.0, i / segments))
        if i < segments:
            b = i * 2
            tris.extend([b, b + 1, b + 2, b + 1, b + 3, b + 2])
    return Mesh(vertices=verts, triangles=tris, uvs=uvs, mode="triangle")
def create_earth_texture(season="Spring"):
    w, h = 1024, 512
    if season == "Winter":
        land_main, land_dry, forest, mtn = (232, 238, 245), (205, 210, 220), (185, 200, 210), (245, 248, 252)
    elif season == "Autumn":
        land_main, land_dry, forest, mtn = (178, 118, 52), (212, 172, 102), (138, 82, 38), (155, 135, 115)
    elif season == "Summer":
        land_main, land_dry, forest, mtn = (55, 138, 52), (224, 190, 118), (34, 98, 38), (140, 130, 115)
    else:  # Spring
        land_main, land_dry, forest, mtn = (72, 162, 68), (215, 184, 118), (46, 125, 50), (145, 138, 125)

    ocean_deep = (14, 58, 148)
    ocean_shallow = (32, 115, 195)
    img = Image.new("RGB", (w, h), ocean_deep)
    px = img.load()

    for y in range(h):
        lat = abs((y / (h - 1)) - 0.5) * 2.0
        for x in range(w):
            wave = math.sin(x * 0.03 + y * 0.05) * 5
            px[x, y] = (
                max(8, min(255, int(14 + (1 - lat) * 12 + wave))),
                max(40, min(255, int(62 + (1 - lat) * 32 + wave))),
                max(115, min(255, int(155 + (1 - lat) * 38 + wave)))
            )

    draw = ImageDraw.Draw(img)

    # Sığ kıyı şeritleri + Kıtalar + Adalar
    continents = [
        # Kuzey Amerika
        ([(140, 82), (265, 72), (335, 108), (305, 176), (255, 212), (225, 248), (195, 190), (145, 135)], land_main),
        # Güney Amerika
        ([(282, 258), (345, 275), (382, 330), (338, 432), (306, 446), (290, 350)], forest),
        # Avrupa
        ([(480, 82), (578, 74), (595, 132), (552, 142), (518, 148), (484, 138)], land_main),
        # Türkiye (Anadolu)
        ([(556, 142), (602, 140), (604, 154), (556, 154)], land_main),
        # Afrika
        ([(476, 162), (568, 166), (624, 228), (590, 352), (552, 386), (516, 290), (468, 228)], land_main),
        # Arap Yarımadası
        ([(578, 166), (628, 168), (642, 212), (595, 218)], land_dry),
        # Asya
        ([(588, 72), (795, 68), (875, 115), (835, 210), (735, 246), (655, 215), (605, 145)], land_main),
        # Hindistan
        ([(690, 195), (735, 198), (714, 255)], forest),
        # Avustralya
        ([(775, 304), (868, 300), (886, 366), (805, 378), (768, 340)], land_dry),
        # Grönland & Büyük Adalar (İngiltere, Madagaskar, Japonya, Endonezya)
        ([(350, 34), (425, 30), (410, 84), (356, 76)], (238, 244, 250)),
        ([(468, 98), (482, 96), (484, 116), (468, 116)], land_main),
        ([(612, 315), (626, 312), (622, 352), (608, 350)], forest),
        ([(855, 135), (872, 130), (866, 165), (852, 162)], land_main),
        ([(775, 255), (845, 262), (840, 278), (770, 272)], forest),
    ]

    for poly, col in continents:
        draw.polygon(poly, fill=col, outline=ocean_shallow)

    # Akdeniz, Karadeniz, Kızıldeniz ve Basra Körfezi detayları
    draw.polygon([(488, 144), (558, 146), (562, 162), (486, 158)], fill=ocean_shallow)  # Akdeniz
    draw.polygon([(558, 126), (596, 126), (594, 139), (558, 139)], fill=ocean_shallow)  # Karadeniz
    draw.line([(568, 166), (594, 218)], fill=ocean_shallow, width=6)                     # Kızıldeniz

    # Sahra Çölü, Amazon Ormanları ve Himalayalar
    draw.ellipse((475, 170, 575, 222), fill=land_dry)
    draw.ellipse((295, 280, 355, 340), fill=(28, 95, 34))
    draw.ellipse((680, 155, 765, 182), fill=mtn)

    # Kutup buzulları
    draw.rectangle((0, 0, w, 26), fill=(244, 248, 254))
    draw.rectangle((0, h - 34, w, h), fill=(244, 248, 254))

    img = img.filter(ImageFilter.SMOOTH)
    return Texture(img)

def create_moon_texture():
    w, h = 256, 128
    img = Image.new("RGB", (w, h), (168, 168, 172))
    draw = ImageDraw.Draw(img)
    rng = random.Random(101)
    for _ in range(85):
        cx, cy = rng.randint(0, w), rng.randint(8, h - 8)
        cr = rng.randint(2, 11)
        draw.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=(125, 125, 130), outline=(198, 198, 202))
    return Texture(img.filter(ImageFilter.SMOOTH))

class PlanetAndSolarSystem(Entity):
    """Ev merkezde kalırken Dünya'yı Güneş'in 3. yörüngesine oturtan sistem."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.base_earth_radius = 45.0
        self.space_earth_radius = 12.0
        self.earth_orbit_dist = 130.0
        self.last_earth_season = "Spring"

        self.earth_textures = {
            s: create_earth_texture(s) for s in ["Spring", "Summer", "Autumn", "Winter"]
        }

        self.earth_pivot = Entity(parent=self, position=(0, -self.base_earth_radius, 0))

        # Gerçek kıtalı Dünya yüzeyi (Avrupa/Türkiye yukarı bakacak şekilde hizalı)
        self.earth_surface = Entity(
            parent=self.earth_pivot,
            model="sphere",
            scale=2.0,
            rotation=(42, -95, 0),
            texture=self.earth_textures["Spring"],
            color=color.white,
            unlit=False
        )


        # İnce mavi atmosfer halesi
        self.earth_atmosphere = Entity(
            parent=self.earth_pivot,
            model="sphere",
            scale=2.08,
            color=rgb(95, 175, 255, 48),
            unlit=True
        )
        # Gece parlayan şehir ışıkları noktaları (Avrupa, Türkiye, Asya, Amerika)
        self.city_lights = []
        city_coords = [
            (0.15, 0.68, 0.71), (0.28, 0.62, 0.73), (0.35, 0.58, 0.73),  # Avrupa & Türkiye
            (0.62, 0.45, 0.64), (0.78, 0.48, 0.39), (0.85, 0.52, 0.05),  # Hindistan, Çin, Japonya
            (-0.55, 0.60, 0.58), (-0.72, 0.55, 0.42), (-0.45, -0.45, 0.77) # K. ve G. Amerika
        ]
        for cx, cy, cz in city_coords:
            pos = Vec3(cx, cy, cz).normalized() * 1.004
            dot = Entity(
                parent=self.earth_surface,
                model="sphere",
                scale=0.045,
                position=pos,
                color=rgb(255, 205, 95, 210),
                unlit=True
            )
            self.city_lights.append(dot)

        # Dünya'nın uydusu Ay (gerçek krater dokulu ve yörüngeli)
        self.earth_moon = Entity(
            parent=self.earth_pivot,
            model="sphere",
            scale=0.52,
            texture=create_moon_texture(),
            color=color.white,
            unlit=False
        )

        self.satellites = []
        for idx in range(3):
            sat = Entity(parent=self.earth_pivot)
            Entity(parent=sat, model="cube", scale=(0.03, 0.03, 0.05), color=rgb(220, 225, 235), unlit=True)
            Entity(parent=sat, model="cube", scale=(0.14, 0.005, 0.035), color=rgb(50, 120, 225), unlit=True)
            self.satellites.append({"root": sat, "radius": 1.22 + idx * 0.12, "speed": 0.5 + idx * 0.15, "offset": idx * 2.1})

        self.solar_root = Entity(parent=self)
        Entity(parent=self.solar_root, model="sphere", scale=55, color=rgb(255, 195, 40), unlit=True)
        Entity(parent=self.solar_root, model="sphere", scale=68, color=rgb(255, 130, 20, 75), unlit=True)

        earth_ring_verts = [
            Vec3(math.cos(math.radians(a)) * self.earth_orbit_dist, 0, math.sin(math.radians(a)) * self.earth_orbit_dist)
            for a in range(0, 361, 4)
        ]
        Entity(
            parent=self.solar_root,
            model=Mesh(vertices=earth_ring_verts, mode="line", thickness=1.5),
            color=rgb(90, 180, 255, 110),
            unlit=True
        )

        planet_data = [
            ("Mercury", 55,  4.5,  rgb(165, 160, 155), 1.6, 18),
            ("Venus",   90,  8.5,  rgb(235, 190, 115), 1.2, -8),
            ("Mars",    175, 7.2,  rgb(215, 85, 55),   0.8, 25),
            ("Jupiter", 240, 22.0, rgb(225, 195, 155), 0.45, 45),
            ("Saturn",  310, 18.5, rgb(235, 210, 155), 0.32, 38),
            ("Uranus",  375, 13.0, rgb(140, 225, 240), 0.22, -30),
            ("Neptune", 430, 12.0, rgb(65, 105, 240),  0.16, 32),
        ]
        self.planets = []
        for idx, (name, dist, size, atm_col, spd, spin_spd) in enumerate(planet_data):
            tex = create_planet_texture(name)
            p = Entity(
                parent=self.solar_root,
                model="sphere",
                scale=size,
                texture=tex,
                color=color.white,
                unlit=False  # Güneş ışığına göre gerçek gece-gündüz gölgesi alır
            )

            # İnce atmosfer parıltısı (Fresnel benzeri dış hale)
            Entity(
                parent=p,
                model="sphere",
                scale=1.045,
                color=color.rgba(atm_col.r, atm_col.g, atm_col.b, 0.18),
                unlit=True
            )

            # Gerçek boşluklu, çok katmanlı Satürn halkaları
            if name == "Saturn":
                ring_holder = Entity(parent=p, rotation=(22, 0, 18))
                for ir, orad, rcol in [
                    (1.30, 1.55, rgb(165, 148, 115, 150)),
                    (1.58, 1.98, rgb(232, 212, 168, 225)),
                    (2.03, 2.38, rgb(195, 178, 142, 185)),
                    (2.41, 2.52, rgb(155, 140, 115, 95)),
                ]:
                    Entity(
                        parent=ring_holder,
                        model=create_ring_mesh(ir, orad),
                        color=rcol,
                        double_sided=True,
                        unlit=True
                    )

            # Uranüs'ün 98 derece eğik ince buz halkası
            if name == "Uranus":
                u_holder = Entity(parent=p, rotation=(10, 0, 86))
                Entity(
                    parent=u_holder,
                    model=create_ring_mesh(1.55, 1.72),
                    color=rgb(185, 240, 250, 110),
                    double_sided=True,
                    unlit=True
                )

            # Jüpiter'in 4 Galilei uydusu
            if name == "Jupiter":
                for m_idx, (m_dist, m_size, m_col) in enumerate([
                    (1.32, 0.08, rgb(235, 200, 90)),
                    (1.52, 0.07, rgb(225, 215, 195)),
                    (1.75, 0.11, rgb(175, 165, 150)),
                    (2.00, 0.09, rgb(135, 125, 115)),
                ]):
                    ang = m_idx * 1.5
                    Entity(
                        parent=p,
                        model="sphere",
                        scale=m_size,
                        position=(math.cos(ang) * m_dist, 0, math.sin(ang) * m_dist),
                        color=m_col,
                        unlit=False
                    )

            ring_verts = [Vec3(math.cos(math.radians(a)) * dist, 0, math.sin(math.radians(a)) * dist) for a in range(0, 361, 6)]
            Entity(parent=self.solar_root, model=Mesh(vertices=ring_verts, mode="line", thickness=1), color=rgb(255, 255, 255, 45), unlit=True)
            self.planets.append({"entity": p, "dist": dist, "speed": spd, "spin": spin_spd, "offset": idx * 1.1})

    def update_cosmos(self, cam_dist, sim_hours, season_land_col):
        earth_t = smoothstep(40.0, 105.0, cam_dist)
        space_t = smoothstep(130.0, 240.0, cam_dist)

        current_radius = lerp(self.base_earth_radius, self.space_earth_radius, space_t) * max(0.01, earth_t)

        self.earth_pivot.enabled = earth_t > 0.01
        if self.earth_pivot.enabled:
            self.earth_pivot.scale = current_radius
            self.earth_pivot.position = Vec3(0, -current_radius, 0)
            self.earth_surface.rotation_y += time.dt * 12

            moon_ang = sim_hours * 0.045
            self.earth_moon.position = Vec3(math.cos(moon_ang) * 3.2, 0.35, math.sin(moon_ang) * 3.2)
            self.earth_moon.rotation_y = -math.degrees(moon_ang)

        orbit_t = smoothstep(85.0, 150.0, cam_dist)
        for s in self.satellites:
            s["root"].enabled = orbit_t > 0.02
            if s["root"].enabled:
                ang = (sim_hours * 0.35 * s["speed"]) + s["offset"]
                s["root"].x = math.cos(ang) * s["radius"]
                s["root"].z = math.sin(ang) * s["radius"]
                s["root"].rotation_y = -math.degrees(ang)

        earth_angle = sim_hours * 0.08
        earth_offset_from_sun = Vec3(
            math.cos(earth_angle) * self.earth_orbit_dist,
            0,
            math.sin(earth_angle) * self.earth_orbit_dist
        )


        solar_t = smoothstep(140.0, 230.0, cam_dist)
        self.solar_root.enabled = solar_t > 0.01
        if self.solar_root.enabled:
            self.solar_root.scale = max(0.01, solar_t)
            self.solar_root.position = Vec3(0, -current_radius, 0) - (earth_offset_from_sun * solar_t)

            for item in self.planets:
                ang = (sim_hours * 0.15 * item["speed"]) + item["offset"]
                item["entity"].x = math.cos(ang) * item["dist"]
                item["entity"].z = math.sin(ang) * item["dist"]
                item["entity"].rotation_y += time.dt * 25
class ModernConcreteVilla(Entity):
    """Beton teras, kolonlar, gece parlayan panoramik camlar ve havuzlu modern villa."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.night_windows = []

        concrete_light = rgb(165, 168, 172)
        concrete_dark = rgb(95, 98, 104)
        wall_white = rgb(238, 236, 230)
        wood_accent = rgb(145, 95, 55)

        Entity(parent=self, model="cube", scale=(14, 0.4, 12), position=(0, 0.2, 0), color=concrete_light)
        Entity(parent=self, model="cube", scale=(14.4, 0.15, 12.4), position=(0, 0.07, 0), color=concrete_dark)

        Entity(parent=self, model="cube", scale=(7.5, 3.2, 6.5), position=(-1.8, 2.0, -1.2), color=wall_white)
        Entity(parent=self, model="cube", scale=(2.2, 3.2, 1.2), position=(2.5, 2.0, -2.5), color=wood_accent)

        Entity(parent=self, model="cube", scale=(0.45, 3.2, 0.45), position=(4.8, 2.0, 3.8), color=concrete_dark)
        Entity(parent=self, model="cube", scale=(0.45, 3.2, 0.45), position=(4.8, 2.0, -3.8), color=concrete_dark)

        Entity(parent=self, model="cube", scale=(12.2, 0.4, 9.6), position=(0.2, 3.8, -0.4), color=concrete_light)
        Entity(parent=self, model="cube", scale=(8.2, 3.0, 6.8), position=(0.8, 5.5, -0.8), color=wall_white)
        Entity(parent=self, model="cube", scale=(3.0, 3.0, 4.0), position=(-3.5, 5.5, -1.5), color=concrete_dark)
        Entity(parent=self, model="cube", scale=(12.8, 0.45, 10.2), position=(0.2, 7.2, -0.4), color=concrete_dark)
        Entity(parent=self, model="cube", scale=(11.8, 0.9, 0.1), position=(0.2, 4.4, 4.2), color=rgb(150, 210, 240, 110))

        win_specs = [
            ((4.5, 2.2, 0.15), (-1.8, 2.0, 2.08)),
            ((5.5, 2.1, 0.15), (0.8, 5.5, 2.63)),
            ((0.15, 2.1, 4.2), (4.93, 5.5, -0.8)),
        ]
        for w_scale, w_pos in win_specs:
            w = Entity(parent=self, model="cube", scale=w_scale, position=w_pos, color=rgb(45, 65, 85), unlit=False)
            self.night_windows.append(w)

        Entity(parent=self, model="cube", scale=(5.2, 0.45, 7.2), position=(8.5, 0.22, 0.5), color=concrete_light)
        Entity(parent=self, model="cube", scale=(4.4, 0.48, 6.4), position=(8.5, 0.24, 0.5), color=rgb(45, 185, 235, 210))

        for step in range(6):
            Entity(
                parent=self,
                model="cube",
                scale=(2.2, 0.12, 1.1),
                position=(-1.8, 0.06, 6.8 + step * 1.6),
                color=concrete_light
            )

    def set_night_mode(self, is_night):
        for w in self.night_windows:
            w.unlit = is_night
            w.color = rgb(255, 215, 115) if is_night else rgb(45, 65, 85)

class WorldSystem(Entity):
    SEASONS = ["Spring", "Summer", "Autumn", "Winter"]
    MOON_PHASES = ["New Moon", "Half Moon", "Full Moon", "Waning Moon"]

    def __init__(self, day_duration=45, start_hour=7.0, days_per_season=5, auto_weather=True, **kwargs):
        super().__init__(**kwargs)
        self.day_duration = day_duration
        self.current_hour = start_hour
        self.day_count = 1
        self.days_per_season = days_per_season
        self.season_index = 0
        self.auto_weather = auto_weather
        self.time_scale = 1.0
        self.paused = False
        self.cam_dist = 15.0

        self.events = {}
        self.night_lamps = []
        self.villa_ref = None

        self.sky = Sky(texture=None)
        self.sun = DirectionalLight()
        self.ambient = AmbientLight(color=rgb(100, 100, 100, 120))
        self.moon = Entity(model="sphere", scale=3.2, color=rgb(235, 235, 215), position=(0, 48, 75), unlit=True)

        star_verts = []
        for _ in range(450):
            theta = random.uniform(0, math.tau)
            phi = random.uniform(0.05, math.pi * 0.85)
            r = random.uniform(260, 520)
            star_verts.append(Vec3(
                r * math.sin(phi) * math.cos(theta),
                r * math.cos(phi),
                r * math.sin(phi) * math.sin(theta)
            ))
        self.star_field = Entity(
            model=Mesh(vertices=star_verts, mode="point", thickness=2.5),
            color=color.rgba(1, 1, 1, 0),
            unlit=True
        )

        self.fireflies = [
            Entity(
                model="sphere",
                scale=0.1,
                color=rgb(190, 255, 80, 220),
                position=(random.uniform(-18, 18), random.uniform(0.6, 2.5), random.uniform(-18, 18)),
                unlit=True,
                enabled=False
            ) for _ in range(12)
        ]

        self.wind = WindSystem()
        self.weather = WeatherSystem(self.wind)
        self.cosmos = PlanetAndSolarSystem()
        self.weather.set_weather("clear")

    def register_event(self, hour_int, callback):
        self.events.setdefault(hour_int, []).append(callback)

    def register_night_lamp(self, entity):
        self.night_lamps.append(entity)

    def next_season(self):
        self.season_index = (self.season_index + 1) % len(self.SEASONS)
        if self.auto_weather:
            self._roll_seasonal_weather()

    def _roll_seasonal_weather(self):
        season = self.SEASONS[self.season_index]
        if season == "Winter":
            choice = random.choice(["snow", "snow", "fog", "clear"])
        elif season == "Autumn":
            choice = random.choice(["rain", "fog", "clear", "storm"])
        elif season == "Summer":
            choice = random.choice(["clear", "clear", "clear", "storm"])
        else:
            choice = random.choice(["clear", "clear", "rain"])
        self.weather.set_weather(choice)

    def skip_hours(self, hours):
        prev_day = self.day_count
        total = self.current_hour + hours
        self.day_count += int(total // 24)
        self.current_hour = total % 24.0
        if self.day_count > prev_day:
            self._on_new_day()
        self._update_environment()

    def _on_new_day(self):
        if (self.day_count - 1) % self.days_per_season == 0:
            self.next_season()
        elif self.auto_weather:
            self._roll_seasonal_weather()

    def save_state(self, filepath="world_state.json"):
        data = {
            "day_count": self.day_count,
            "current_hour": self.current_hour,
            "season_index": self.season_index,
            "weather": self.weather.current_weather
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load_state(self, filepath="world_state.json"):
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.day_count = data["day_count"]
        self.current_hour = data["current_hour"]
        self.season_index = data["season_index"]
        self.weather.set_weather(data["weather"])
        self._update_environment()

    def update(self):
        self.cam_dist = abs(camera.z)
        self.weather.cam_dist = self.cam_dist


        self.wind.update(time.dt, self.weather.current_weather)
        if not self.paused:
            prev_hour_int = int(self.current_hour)
            self.current_hour += time.dt * (24.0 / self.day_duration) * self.time_scale

            if self.current_hour >= 24.0:
                self.current_hour -= 24.0
                self.day_count += 1
                self._on_new_day()

            new_hour_int = int(self.current_hour)
            if new_hour_int != prev_hour_int and new_hour_int in self.events:
                for func in self.events[new_hour_int]:
                    func(self.day_count, new_hour_int)

        total_sim_hours = (self.day_count - 1) * 24.0 + self.current_hour
        self.cosmos.update_cosmos(self.cam_dist, total_sim_hours, self.get_season_ground_color())
        self._update_environment()

    def _update_environment(self):
        is_night = self.current_hour < 6.0 or self.current_hour > 18.0
        space_blend = smoothstep(65.0, 145.0, self.cam_dist)
        season = self.SEASONS[self.season_index]

        self.sun.rotation_x = ((self.current_hour - 6.0) / 24.0) * 360.0

        if self.villa_ref:
            self.villa_ref.set_night_mode(is_night)

        phase_idx = (self.day_count - 1) % 4
        self.moon.enabled = is_night or (space_blend > 0.35)
        self.moon.scale = 2.0 + (phase_idx * 0.6)

        night_star_vis = 1.0 if (is_night and self.weather.current_weather == "clear") else 0.0
        star_vis = max(night_star_vis, space_blend)
        self.star_field.enabled = star_vis > 0.02
        if self.star_field.enabled:
            twinkle = 0.75 + 0.25 * math.sin(time.time() * 2.5)
            self.star_field.color = color.rgba(1, 1, 1, twinkle * star_vis)

        show_fireflies = is_night and season != "Winter" and self.weather.current_weather == "clear" and space_blend < 0.3
        for i, ff in enumerate(self.fireflies):
            ff.enabled = show_fireflies
            if show_fireflies:
                ff.y += math.sin(time.time() * 2.5 + i) * time.dt * 0.4

        for lamp in self.night_lamps:
            lamp.enabled = is_night

        if 6.0 <= self.current_hour <= 18.0:
            progress = 1.0 - abs(self.current_hour - 12.0) / 6.0
            noon_col = rgb(150, 200, 235) if season == "Winter" else rgb(105, 190, 255)
            dawn_col = rgb(255, 120, 50) if season == "Autumn" else rgb(255, 150, 75)
            surface_sky = lerp(dawn_col, noon_col, progress)
            light_power = lerp(0.4, 1.0, progress)
        else:
            surface_sky = rgb(10, 14, 34)
            light_power = 0.2 + (phase_idx * 0.03)

        if self.weather.current_weather != "clear":
            surface_sky = lerp(surface_sky, rgb(75, 80, 90), 0.65)
            light_power *= 0.55

        deep_space_col = rgb(4, 6, 15)
        self.sky.color = lerp(surface_sky, deep_space_col, space_blend)
        self.sun.color = color.white * max(0.35, light_power)
        self.ambient.color = color.rgba(0.5, 0.55, 0.65, max(0.25, light_power))

    def get_season_ground_color(self):
        s = self.SEASONS[self.season_index]
        if s == "Spring": return rgb(75, 165, 80)
        if s == "Summer": return rgb(50, 130, 60)
        if s == "Autumn": return rgb(175, 110, 45)
        return rgb(230, 238, 245)

    def get_altitude_zone(self):
        d = self.cam_dist
        if d < 45: return "VILLA & GARDEN"
        if d < 110: return "PLANET EARTH CURVATURE"
        if d < 175: return "EARTH ORBIT & SATELLITES"
        return "SOLAR SYSTEM (DEEP SPACE)"

    def get_status_text(self):
        h = int(self.current_hour)
        m = int((self.current_hour - h) * 60)
        season = self.SEASONS[self.season_index]
        spd = "PAUSED" if self.paused else f"{self.time_scale}x"
        return (
            f"Day {self.day_count} ({season}) | {h:02d}:{m:02d} | Distance: {int(self.cam_dist)}m [{self.get_altitude_zone()}]\n"
            f"Weather: {self.weather.current_weather.upper()} | Wind: {self.wind.speed:.1f} m/s | Speed: {spd}"
        )

if __name__ == "__main__":
    app = Ursina()
    window.title = "Ursina WorldSystem - Villa -> Planet Earth -> Solar System"

    home_root = Entity()
    garden_ground = Entity(parent=home_root, model="plane", scale=65, texture="white_cube", texture_scale=(32, 32))
    villa = ModernConcreteVilla(parent=home_root)

    world = WorldSystem(day_duration=45, start_hour=7.0, auto_weather=False)
    world.villa_ref = villa

    lamp_positions = [(-4.2, 6.8), (-4.2, 11.6), (11.8, 4.5)]
    for lx, lz in lamp_positions:
        Entity(parent=home_root, model="cube", scale=(0.18, 3.2, 0.18), position=(lx, 1.6, lz), color=rgb(55, 58, 62))
        bulb = Entity(parent=home_root, model="sphere", scale=0.4, position=(lx, 3.3, lz), color=rgb(255, 225, 130), unlit=True)
        world.register_night_lamp(bulb)

    tree_positions = [(-11, -6), (-13, 4), (-9, 13), (14, -7), (16, 8), (6, -11)]
    tree_foliage = []
    for tx, tz in tree_positions:
        Entity(parent=home_root, model="cube", scale=(0.5, 2.4, 0.5), position=(tx, 1.2, tz), color=rgb(105, 70, 45))
        leaves = Entity(parent=home_root, model="sphere", scale=(2.8, 3.2, 2.8), position=(tx, 3.4, tz), color=rgb(55, 145, 65))
        tree_foliage.append(leaves)

    info_ui = Text(text="", position=(-0.86, 0.46), scale=1.08)
    help_ui = Text(
        text="[Scroll] Zoom | [SPACE] Pause | [+/-] Speed | [T] +2h | [M] Season | [1-5] Weather",
        position=(-0.86, -0.46),
        scale=0.82,
        color=color.yellow
    )

    def input(key):
        if key == "space": world.paused = not world.paused
        elif key in ["+", "="]: world.time_scale = min(10.0, world.time_scale + 1.0)
        elif key == "-": world.time_scale = max(1.0, world.time_scale - 1.0)
        elif key == "t": world.skip_hours(2)
        elif key == "m": world.next_season()
        elif key == "1": world.weather.set_weather("clear")
        elif key == "2": world.weather.set_weather("rain")
        elif key == "3": world.weather.set_weather("snow")
        elif key == "4": world.weather.set_weather("fog")
        elif key == "5": world.weather.set_weather("storm")
        elif key == "f5":
            world.save_state()
            print("[SAVE] World state saved.")
        elif key == "f9":
            world.load_state()
            print("[LOAD] World state loaded.")

    def update():
        info_ui.text = world.get_status_text()

        home_scale = lerp(1.0, 0.02, smoothstep(35.0, 140.0, world.cam_dist))
        home_root.scale = home_scale
        home_root.enabled = world.cam_dist < 165.0

        ground_keep = 1.0 - smoothstep(45.0, 95.0, world.cam_dist)
        garden_ground.enabled = ground_keep > 0.02
        garden_ground.scale = max(15.0, 65.0 * ground_keep)
        garden_ground.color = lerp(garden_ground.color, world.get_season_ground_color(), time.dt * 2)

        season = world.SEASONS[world.season_index]
        leaf_col = rgb(235, 242, 248) if season == "Winter" else (rgb(195, 105, 40) if season == "Autumn" else rgb(55, 145, 65))
        wind_sway = math.sin(time.time() * world.wind.speed * 0.8) * 0.04 * world.wind.speed
        for leaves in tree_foliage:
            leaves.color = lerp(leaves.color, leaf_col, time.dt * 2)
            leaves.rotation_z = wind_sway

    ec = EditorCamera()

    def update_camera_focus():
        dist = abs(camera.z)
        if dist > 1498.0:
            camera.z = -1498.0

        focus_t = smoothstep(170.0, 320.0, dist)
        target_pos = lerp(Vec3(0, 1.5, 0), world.cosmos.solar_root.position, focus_t)
        ec.position = lerp(ec.position, target_pos, time.dt * 5.0)

    Entity(update=update_camera_focus)
    app.run()
