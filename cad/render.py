"""Рендери FC Doctor: зібраний, розібраний (exploded) з виносками, розріз і GIF-анімація складання."""
import os, sys, math
import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fc_doctor as F

OUT = F.OUT
STL = os.path.join(OUT, "stl")
REN = os.path.join(OUT, "renders")
os.makedirs(REN, exist_ok=True)
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
FONT_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)

pv.OFF_SCREEN = True

# (назва, колір, зсув по Z при розбиранні, підпис)
SPEC = [
    ("bottom_shell", (0.16, 0.18, 0.20), -46, "Нижній корпус (PETG)"),
    ("feet", (0.05, 0.05, 0.05), -66, None),
    ("screws", (0.60, 0.60, 0.63), -92, "4 гвинти M2.5×16"),
    ("battery", (0.20, 0.42, 0.85), -24, "LiPo 1S 1500 мА·год"),
    ("main_pcb", (0.05, 0.38, 0.22), 0, "Плата: ESP32-S3, USB-host, заряд"),
    ("esp32s3", (0.78, 0.78, 0.80), 0, None),
    ("usb_host", (0.85, 0.85, 0.88), 0, "USB-C «до дрона»"),
    ("usb_charge", (0.85, 0.85, 0.88), 0, None),
    ("jst_gh", (0.95, 0.95, 0.92), 0, "UART JST-GH (ELRS)"),
    ("microsd", (0.80, 0.80, 0.82), 0, "microSD: прошивки, бекапи"),
    ("switch", (0.20, 0.20, 0.22), 0, None),
    ("ip5306", (0.10, 0.10, 0.10), 0, None),
    ("inductor", (0.25, 0.25, 0.27), 0, None),
    ("ina219", (0.10, 0.10, 0.10), 0, None),
    ("tps2553", (0.10, 0.10, 0.10), 0, None),
    ("buzzer", (0.10, 0.10, 0.10), 0, None),
    ("tact_switches", (0.15, 0.15, 0.17), 0, None),
    ("led", (1.0, 1.0, 1.0), 0, None),
    ("header", (0.08, 0.08, 0.08), 0, None),
    ("display_pcb", (0.08, 0.12, 0.30), 24, "Екран 2.0\" IPS 240×320"),
    ("display_glass", (0.03, 0.03, 0.04), 24, None),
    ("display_active", (0.10, 0.45, 0.80), 24, None),
    ("bumper", (0.95, 0.45, 0.05), 104, "TPU-бампер (одягається останнім)"),
    ("light_pipe", (0.85, 0.95, 1.0), 52, None),
    ("button_caps", (0.92, 0.92, 0.90), 52, "Кнопки ◀ OK ▶"),
    ("test_cap", (0.95, 0.45, 0.05), 52, "Кнопка TEST"),
    ("top_shell", (0.24, 0.26, 0.30), 74, "Верхній корпус (PETG)"),
]
TRANSLUCENT = {}
ANCH = {"screws": (24, -47, 8), "main_pcb": (26, -10, 12.6), "esp32s3": (-12, 30, 16),
        "usb_host": (-8, 54, 14.3), "jst_gh": (12, 53, 16.5), "microsd": (-24, 9, 14.5),
        "battery": (17, -8, 6), "bottom_shell": (32, -20, 7), "top_shell": (32, 0, 22),
        "display_pcb": (0, 22, 24), "bumper": (33.8, 10, 14), "button_caps": (17, -17, 21),
        "test_cap": (8, -36, 20)}

meshes = {n: pv.read(os.path.join(STL, f"{n}.stl")) for n, *_ in SPEC}


def screen_image(active_mesh_bounds):
    """Імітація інтерфейсу на екрані: текстура для display_active."""
    w, h = 240, 320
    im = Image.new("RGB", (w, h), (8, 14, 22))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    d.rectangle([0, 0, w, 34], fill=(20, 32, 48))
    d.text((10, 7), "FC DOCTOR", font=f, fill=(255, 140, 30))
    d.text((176, 10), "87%", font=fs, fill=(150, 220, 150))
    rows = [("Плата", "SPBEF405", (220, 220, 220)), ("Betaflight", "4.5.2", (220, 220, 220)),
            ("Гіро", "OK", (90, 220, 120)), ("Баро", "OK", (90, 220, 120)),
            ("Приймач", "ELRS OK", (90, 220, 120)), ("Мотори", "4/4", (90, 220, 120)),
            ("VTX", "NO SMA?", (255, 180, 40)), ("Струм USB", "0.21 A", (220, 220, 220))]
    y = 46
    for k, v, c in rows:
        d.text((10, y), k, font=fs, fill=(150, 165, 180))
        d.text((130, y), v, font=fs, fill=c)
        y += 28
    d.rounded_rectangle([10, 280, 230, 312], radius=6, fill=(30, 140, 70))
    d.text((52, 286), "ГОТОВИЙ ДО ПОЛЬОТУ", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13), fill=(255, 255, 255))
    return im


def textured_screen(mesh):
    m = mesh.copy()
    b = m.bounds
    pts = m.points
    u = (pts[:, 0] - b[0]) / (b[1] - b[0])
    v = (pts[:, 1] - b[2]) / (b[3] - b[2])
    m.active_texture_coordinates = np.c_[u, v]
    im = screen_image(b)
    tex = pv.Texture(np.array(im))
    return m, tex


def make_plotter(size=(1800, 1400)):
    p = pv.Plotter(off_screen=True, window_size=size, lighting="three lights")
    p.set_background("#f4f5f7", top="#ffffff")
    p.enable_anti_aliasing("ssaa")
    return p


def add_parts(p, explode=0.0, skip=(), cut=None, alpha=None):
    anchors = {}
    for n, col, dz, label in SPEC:
        if n in skip:
            continue
        m = meshes[n].translate((0, 0, dz * explode), inplace=False)
        if cut is not None:
            mm = m.clean().triangulate()
            try:
                c = mm.clip_closed_surface(normal=(-1, 0, 0), origin=(cut, 0, 0))
            except Exception:
                c = mm.clip(normal=(1, 0, 0), origin=(cut, 0, 0), invert=True)
            if c.n_points == 0:
                continue
            m = c
        kw = dict(smooth_shading=False, specular=0.35, specular_power=25, ambient=0.18, diffuse=0.85)
        if n == "display_active" and cut is None:
            sm, tex = textured_screen(m)
            p.add_mesh(sm, texture=tex, ambient=0.6, diffuse=0.5)
        else:
            op = 1.0
            if alpha and n in alpha:
                op = alpha[n]
            p.add_mesh(m, color=col, opacity=op, **kw)
            if n in ("bottom_shell", "top_shell", "bumper", "test_cap", "button_caps"):
                edges = m.extract_feature_edges(feature_angle=35, boundary_edges=False, non_manifold_edges=False, manifold_edges=False)
                if edges.n_points:
                    p.add_mesh(edges, color=(0.05, 0.05, 0.06) if n != "bottom_shell" else (0.4, 0.42, 0.45), line_width=1.2)
        if label and n in ANCH:
            ax, ay, az = ANCH[n]
            anchors[label] = (ax, ay, az + dz * explode)
        elif label:
            b = m.bounds
            anchors[label] = (b[1] if n not in ("usb_host", "jst_gh") else (b[0] + b[1]) / 2,
                              (b[2] + b[3]) / 2 if n not in ("usb_host", "jst_gh") else b[3],
                              (b[4] + b[5]) / 2)
    return anchors


def to_screen(p, xyz):
    r = p.renderer
    r.SetWorldPoint(*xyz, 1.0)
    r.WorldToDisplay()
    x, y, _ = r.GetDisplayPoint()
    h = p.window_size[1]
    return x, h - y


def annotate(img_path, labels_px, title=None, subtitle=None, side_x=None):
    im = Image.open(img_path).convert("RGB")
    d = ImageDraw.Draw(im)
    W_, H_ = im.size
    if title:
        d.text((50, 36), title, font=FONT_B, fill=(25, 28, 34))
    if subtitle:
        d.text((52, 92), subtitle, font=FONT, fill=(95, 100, 110))
    # виноски праворуч, впорядковані по висоті
    items = sorted(labels_px.items(), key=lambda kv: kv[1][1])
    if side_x is None:
        side_x = W_ - 520
    n = len(items)
    ys = np.linspace(170, H_ - 90, n) if n > 1 else [H_ / 2]
    for (lbl, (x, y)), ty in zip(items, ys):
        d.line([(x, y), (side_x - 20, ty), (side_x - 6, ty)], fill=(255, 120, 20), width=3)
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(255, 120, 20))
        d.text((side_x, ty - 18), lbl, font=FONT, fill=(30, 33, 40))
    im.save(img_path)


def iso_camera(p, elev=28, azim=-55, zoom=1.0, focus=(0, 0, 10), dist=330):
    e, a = math.radians(elev), math.radians(azim)
    pos = (focus[0] + dist * math.cos(e) * math.cos(a), focus[1] + dist * math.cos(e) * math.sin(a), focus[2] + dist * math.sin(e))
    p.camera_position = [pos, focus, (0, 0, 1)]
    p.camera.zoom(zoom)


def render_assembled():
    for name, elev, azim in (("assembled_front", 32, -62), ("assembled_back", 24, 118)):
        p = make_plotter()
        add_parts(p, 0)
        iso_camera(p, elev, azim, zoom=1.25, focus=(0, 0, 12))
        path = os.path.join(REN, f"{name}.png")
        p.screenshot(path)
        p.close()
        if name == "assembled_back":
            annotate(path, {}, "Торець «до дрона»", "USB-C до польотника · UART JST-GH для ELRS · microSD збоку")
        if name == "assembled_front":
            annotate(path, {}, "FC Doctor", "Кишеньковий діагност і прошивальник польотних контролерів · 112×64×25 мм")


def render_top():
    p = make_plotter((1200, 1600))
    add_parts(p, 0)
    p.view_xy()
    p.camera.zoom(1.35)
    path = os.path.join(REN, "top_view.png")
    p.screenshot(path)
    p.close()


def render_exploded():
    p = make_plotter((2600, 2600))
    anchors = add_parts(p, 1.0)
    # осьові лінії складання (гвинти)
    for (x, y) in F.BOSS:
        line = pv.Line((x, y, -92 + 0.6), (x, y, F.H + 74))
        p.add_mesh(line, color=(0.3, 0.55, 0.9), line_width=2, opacity=0.6)
    iso_camera(p, 24, -60, zoom=1.0, focus=(0, 0, 10), dist=520)
    p.camera.zoom(1.0)
    # зсунути модель ліворуч, щоб звільнити місце для виносок
    p.camera.SetWindowCenter(0.32, -0.02)
    path = os.path.join(REN, "exploded.png")
    p.render()
    px = {k: to_screen(p, v) for k, v in anchors.items()}
    p.screenshot(path)
    p.close()
    annotate(path, px, "FC Doctor — як складається", "Знизу вгору: корпус → акумулятор → плата → екран → кнопки → кришка; 4 гвинти знизу", side_x=1880)


def render_section():
    p = make_plotter((2200, 1300))
    add_parts(p, 0, cut=-0.5)
    p.camera_position = [(320, -90, 70), (0, 0, 10), (0, 0, 1)]
    p.camera.zoom(1.7)
    p.camera.SetWindowCenter(0.25, 0.05)
    p.render()
    pts = {"Екран 2.0\" на гребінці": (-0.5, 30, 22.5), "Кнопка TEST": (-0.5, -36, 24),
           "Плата 1.6 мм": (-0.5, -2, 11.8), "LiPo 1S під платою": (-0.5, -15, 6),
           "USB-C «до дрона»": (-8, 52, 14.3)}
    px = {k: to_screen(p, v) for k, v in pts.items()}
    path = os.path.join(REN, "section.png")
    p.screenshot(path)
    p.close()
    annotate(path, px, "Розріз по центру", "Що де стоїть усередині: товщина 25 мм, усе тримається 4 гвинтами", side_x=1640)


def render_gif(frames=48):
    import imageio.v2 as imageio
    imgs = []
    seq = list(np.linspace(1, 0, frames // 2)) + [0] * 6 + list(np.linspace(0, 1, frames // 2)) + [1] * 6
    for i, t in enumerate(seq):
        tt = 0.5 - 0.5 * math.cos(math.pi * t)
        p = make_plotter((900, 1000))
        add_parts(p, tt)
        iso_camera(p, 20, -60 + i * 1.5, zoom=1.0, focus=(0, 0, 8), dist=420)
        p.camera.zoom(1.1)
        imgs.append(p.screenshot(return_img=True))
        p.close()
    imageio.mimsave(os.path.join(REN, "assembly.gif"), imgs, duration=0.08, loop=0)


if __name__ == "__main__":
    what = sys.argv[1:] or ["assembled", "top", "exploded", "section", "gif"]
    if "assembled" in what: render_assembled()
    if "top" in what: render_top()
    if "exploded" in what: render_exploded()
    if "section" in what: render_section()
    if "gif" in what: render_gif()
    print("done")
