import json
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Line, InstructionGroup
from kivy.core.window import Window
from kivy.vector import Vector
from kivy.clock import Clock

class UniverseSimulation(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bodies = []
        self.gravity_enabled = True
        self.planets = []
        self.create_initial_planets()
        Clock.schedule_interval(self.update, 1 / 60.0)

    def create_initial_planets(self):
        for i in range(3):
            x = 200 + i * 100
            y = 300
            with self.canvas:
                Color(0.2, 0.8, 1.0)
                graphic = Ellipse(pos=(x, y), size=(50, 50))
            self.planets.append({
                "graphic": graphic,
                "mass": 1.0,
                "velocity": Vector(0, 0),
                "dragging": False,
                "last_pos": None
            })

    def on_touch_down(self, touch):
        for planet in self.planets:
            if planet["graphic"].collide_point(*touch.pos):
                planet["dragging"] = True
                planet["last_pos"] = Vector(touch.pos)
                return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        for planet in self.planets:
            if planet["dragging"] and planet["last_pos"]:
                current = Vector(touch.pos)
                delta = current - planet["last_pos"]
                planet["velocity"] = delta / (1 / 60.0)
                planet["graphic"].pos = (touch.x - 25, touch.y - 25)
                planet["last_pos"] = current
                return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        for planet in self.planets:
            if planet["dragging"]:
                planet["dragging"] = False
                planet["last_pos"] = None
                return True
        return super().on_touch_up(touch)

    def trigger_ripple_effect(self, center):
        ripple = InstructionGroup()
        color = Color(0.4, 1, 0.4, 0.6)
        ripple.add(color)
        ring = Line(circle=(center[0], center[1], 0), width=2)
        ripple.add(ring)
        self.canvas.add(ripple)

        def expand(dt):
            ring.circle = (center[0], center[1], ring.circle[2] + 4)
            color.a *= 0.9
            if color.a < 0.05:
                self.canvas.remove(ripple)
                Clock.unschedule(expand)

        Clock.schedule_interval(expand, 1 / 60.)

    def compute_gravity(self, planet, others):
        G = 1000
        force = Vector(0, 0)
        for other in others:
            if other is planet:
                continue
            p1 = Vector(planet["graphic"].pos) + Vector(25, 25)
            p2 = Vector(other["graphic"].pos) + Vector(25, 25)
            direction = p2 - p1
            distance_sq = max(direction.length2(), 100)
            strength = G * planet["mass"] * other["mass"] / distance_sq
            force += direction.normalize() * strength
        return force

    def trigger_end_condition(self, center):
        blackhole = InstructionGroup()
        color = Color(0, 0, 0, 1)
        blackhole.add(color)
        collapse = Line(circle=(center.x, center.y, 10), width=5)
        blackhole.add(collapse)
        self.canvas.add(blackhole)

        def expand(dt):
            collapse.circle = (center.x, center.y, collapse.circle[2] + 50)
            if collapse.circle[2] > max(Window.width, Window.height):
                self.canvas.clear()
                self.planets.clear()
                Clock.unschedule(expand)
                self.__init__()

        Clock.schedule_interval(expand, 1 / 30.)

    def update(self, dt):
        for planet in self.planets:
            if planet["mass"] > 100:
                center = Vector(planet["graphic"].pos) + Vector(25, 25)
                self.trigger_end_condition(center)
                return

        collided = set()
        for planet in self.planets[:]:
            if not planet["dragging"]:
                pos = Vector(planet["graphic"].pos)
                gravity = self.compute_gravity(planet, self.planets)
                planet["velocity"] += gravity * dt
                new_pos = pos + planet["velocity"] * dt
                planet["velocity"] *= 0.98

                x, y = new_pos
                radius = planet["graphic"].size[0] / 2
                w, h = Window.width, Window.height

                if x < 0 or x + planet["graphic"].size[0] > w:
                    planet["velocity"].x *= -0.5
                    self.trigger_ripple_effect((x + radius, y + radius))
                    x = max(0, min(x, w - planet["graphic"].size[0]))

                if y < 0 or y + planet["graphic"].size[1] > h:
                    planet["velocity"].y *= -0.5
                    self.trigger_ripple_effect((x + radius, y + radius))
                    y = max(0, min(y, h - planet["graphic"].size[1]))

                planet["graphic"].pos = (x, y)

                for other in self.planets[:]:
                    if planet is other or (planet, other) in collided:
                        continue
                    p1 = Vector(planet["graphic"].pos) + Vector(25, 25)
                    p2 = Vector(other["graphic"].pos) + Vector(25, 25)
                    if p1.distance(p2) < 50:
                        collided.add((planet, other))
                        self.trigger_ripple_effect(p1)
                        total_mass = planet["mass"] + other["mass"]
                        planet["velocity"] = (
                            (planet["velocity"] * planet["mass"] + other["velocity"] * other["mass"]) / total_mass
                        )
                        planet["mass"] = total_mass
                        planet["graphic"].size = [s * 1.1 for s in planet["graphic"].size]

                        burst = InstructionGroup()
                        burst_color = Color(1, 0.6, 0.2, 0.7)
                        burst.add(burst_color)
                        burst_circle = Line(circle=(p1.x, p1.y, 0), width=3)
                        burst.add(burst_circle)
                        self.canvas.add(burst)

                        def animate_burst(dt):
                            burst_circle.circle = (p1.x, p1.y, burst_circle.circle[2] + 5)
                            burst_color.a *= 0.9
                            if burst_color.a < 0.05:
                                self.canvas.remove(burst)
                                Clock.unschedule(animate_burst)

                        Clock.schedule_interval(animate_burst, 1 / 60.)
                        self.canvas.remove(other["graphic"])
                        self.planets.remove(other)

class UniverseApp(App):
    def build(self):
        return UniverseSimulation()

if __name__ == '__main__':
    UniverseApp().run()
