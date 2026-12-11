"""FC Doctor v2: printed case around the ready-made Espressif ESP32-S3-USB-OTG board.
Board dims are approximate (stick format ~88x30 mm) – verify against Espressif drawing before printing.
python fc_doctor_v2.py <out_dir>  -> parts/*.stl, step/*.step, parts.json
"""
import json, os, sys
import cadquery as cq

OUT = sys.argv[1] if len(sys.argv) > 1 else "out_v2"
for d in ("parts", "step"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)

def box(lx, ly, lz, x=0, y=0, z=0, r=0):
    b = cq.Workplane("XY").box(lx, ly, lz, centered=(True, True, False))
    if r > 0:
        b = b.edges("|Z").fillet(r)
    return b.translate((x, y, z))

def cyl(d, h, x=0, y=0, z=0):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z))

P = []
def add(name, shape, color, label, explode, printed=False):
    P.append(dict(name=name, shape=shape, color=color, label=label, explode=list(explode), printed=printed))

B = dict(L=88.0, W=30.0, t=1.6)            # board (approx.)
wall, floor_ = 1.8, 1.6
L, W = B["L"] + 2 * wall + 1.0, B["W"] + 2 * wall + 1.0   # outer
bat = (40.0, 30.0, 6.0)                    # 603040 ~700 mAh
z_bat = floor_
z_pcb = floor_ + bat[2] + 1.2
z_pcb1 = z_pcb + B["t"]
split = z_pcb1 + 1.0
top = z_pcb1 + 6.5
inL, inW = B["L"] + 1.0, B["W"] + 1.0

# ---------- board + parts
pcb = box(B["L"], B["W"], B["t"], z=z_pcb, r=2)
add("board", pcb, "#2a2f7a", "Плата Espressif ESP32-S3-USB-OTG (готова)", (0, 0, 0))
lcd_x = -8.0
add("lcd", box(27.0, 27.0, 2.2, x=lcd_x, z=z_pcb1).union(box(23.4, 23.4, 0.1, x=lcd_x, z=z_pcb1 + 2.2)),
    "#111418", "Екран 1.3\" IPS 240×240 (на платі)", (0, 0, 10))
btn_pos = [(14, 6), (14, -6), (24, 6), (24, -6)]
sw = None
for (bx, by) in btn_pos:
    s = box(5.2, 5.2, 1.5, x=bx, y=by, z=z_pcb1).union(cyl(3.0, 1.0, x=bx, y=by, z=z_pcb1 + 1.5))
    sw = s if sw is None else sw.union(s)
add("buttons_smd", sw, "#c8c8c8", "Кнопки OK / UP / DW / MENU (на платі)", (0, 0, 10))
host = box(14.0, 13.2, 5.8, x=B["L"] / 2 - 7.0 + 2.0, z=z_pcb1)
host = host.cut(box(12, 11.0, 4.4, x=B["L"] / 2 - 4.0, z=z_pcb1 + 0.7))
add("usb_host", host, "#b8bcc2", "USB-A host: до польотника (ключ живлення 5 В з обмеженням струму)", (12, 0, 10))
dev = box(16.0, 12.0, 4.5, x=-B["L"] / 2 - 4.0, z=z_pcb + 0.2)
add("usb_dev", dev, "#b8bcc2", "USB-A штекер: зарядка / оновлення з ПК", (-12, 0, 10))
add("microusb", box(7.5, 5.6, 2.6, x=-30, y=B["W"] / 2 - 2.6, z=z_pcb1), "#9aa0a6", "", (0, 0, 10))
add("sd", box(15, 14, 1.8, x=6, y=0, z=z_pcb - 1.8), "#3a3a3a", "Слот microSD (на платі): прошивки й бекапи", (0, 0, -8))
add("battery", box(*bat, x=-18, z=z_bat, r=1).faces(">Z").edges().fillet(1.0), "#c9ccd1",
    "LiPo 1S 603040 ≈700 мА·год", (0, 0, -26))
add("ina219", box(22.0, 15.0, 3.0, x=28, z=z_bat), "#7a1f3d", "Модуль INA219: струм польотника", (0, 0, -26))

# ---------- printed case
tray = box(L, W, split, r=4).faces("<Z").edges().fillet(1.2)
tray = tray.cut(box(inL, inW, 30, z=floor_, r=2.5))
for sx in (-1, 1):
    for sy in (-1, 1):
        tray = tray.union(box(3, 3, z_pcb - floor_, x=sx * (inL / 2 - 1.5), y=sy * (inW / 2 - 1.5), z=floor_))
tray = tray.cut(box(10, 15, 20, x=L / 2, z=z_pcb1 - 0.5))            # host port window
tray = tray.cut(box(10, 13.5, 20, x=-L / 2, z=z_pcb - 0.6))           # dev plug window
tray = tray.cut(box(9, 6, 4, x=-30, y=W / 2, z=z_pcb1 - 0.8))        # micro-USB
tray = tray.cut(box(30, W + 2, 0.6, x=0, z=0))                       # grip strip groove
add("tray", tray, "#2b2d31", "Нижній корпус PETG", (0, 0, -48), True)

lid = box(L, W, top - split, z=split, r=4).faces(">Z").edges().fillet(1.5)
lid = lid.cut(box(inL, inW, top - split - 1.6, z=split, r=2.5))
lid = lid.cut(box(25.0, 25.0, 10, x=lcd_x, z=top - 3))               # LCD window
for (bx, by) in btn_pos:
    lid = lid.cut(cyl(6.4, 10, x=bx, y=by, z=top - 3))
lid = lid.cut(box(10, 15, 20, x=L / 2, z=split - 0.1).intersect(box(40, 40, top - split - 1.6, x=L / 2, z=split)))
lid = lid.cut(box(10, 13.5, 6, x=-L / 2, z=split - 0.1))
lid = lid.cut(box(9, 6, 3, x=-30, y=W / 2, z=split - 0.1))
try:
    txt = (cq.Workplane("XY").workplane(offset=top - 0.4)
           .text("FC DOCTOR", 4.0, 1, combine=False, halign="center", valign="center",
                 font="DejaVu Sans", kind="bold").translate((lcd_x - 22, 0, 0)).rotate((lcd_x - 22, 0, 0), (lcd_x - 22, 0, 1), 90))
    lid = lid.cut(txt)
except Exception as e:
    print("text skipped", e)
for (bx, by), lab in zip(btn_pos, "OUDM"):
    pass
add("lid", lid, "#ff6a13", "Кришка PETG з вікном екрана", (0, 0, 30), True)

caps = None
for (bx, by) in btn_pos:
    c = cyl(5.8, top - z_pcb1 - 2.3 + 1.2, x=bx, y=by, z=z_pcb1 + 2.5).union(cyl(7.6, 0.8, x=bx, y=by, z=z_pcb1 + 2.5))
    caps = c if caps is None else caps.union(c)
add("caps", caps, "#1b1b1b", "Ковпачки кнопок TPU (під рукавиці)", (0, 0, 20), True)
win = box(26.5, 26.5, 0.8, x=lcd_x, z=top - 2.4)
add("window", win, "#bfe3ff", "Захисне віконце (акрил 0.8 мм)", (0, 0, 40))
cap = box(14, 18, 7.5, x=-L / 2 - 9, z=z_pcb - 2.5, r=2).cut(box(13, 13, 5.2, x=-L / 2 - 6.6, z=z_pcb - 0.4))
add("dev_cap", cap, "#ff6a13", "Ковпачок штекера (від пилу)", (-30, 0, 0), True)

# ---------- export
meta = []
asm = cq.Assembly(name="FC_Doctor_v2")
for p in P:
    cq.exporters.export(p["shape"], os.path.join(OUT, "parts", p["name"] + ".stl"), tolerance=0.03, angularTolerance=0.15)
    if p["printed"]:
        cq.exporters.export(p["shape"], os.path.join(OUT, "step", p["name"] + ".step"))
    asm.add(p["shape"], name=p["name"], color=cq.Color(*[int(p["color"][i:i + 2], 16) / 255 for i in (1, 3, 5)]))
    meta.append(dict(name=p["name"], color=p["color"], label=p["label"], explode=p["explode"], printed=p["printed"]))
asm.save(os.path.join(OUT, "step", "fc_doctor_v2_assembly.step"))
json.dump(dict(outer_mm=[round(L + 9, 1), round(W, 1), round(top, 1)], parts=meta),
          open(os.path.join(OUT, "parts.json"), "w"), ensure_ascii=False, indent=1)
m = sum(p["shape"].val().Volume() for p in P if p["printed"]) / 1000 * 1.27
print("outer", L, W, top, "printed g", round(m, 1))
