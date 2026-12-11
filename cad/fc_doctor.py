"""
FC Doctor — кишеньковий USB-діагност і прошивальник польотних контролерів.
Параметрична модель корпусу та внутрішніх компонентів (CadQuery 2.x).

Система координат:
  X — ширина пристрою, Y — довжина (Y+ = верхній торець з портом "до дрона"),
  Z — висота (Z+ = лицьова панель з екраном).

Запуск:  python3 fc_doctor.py  -> STEP/STL кожної деталі + збірка у ../out
"""
import os
import cadquery as cq

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# ---------------------------------------------------------------- параметри
W, L = 64.0, 112.0          # габарит корпусу X x Y, мм
H_BOT, H_TOP = 14.0, 11.0   # висота нижньої і верхньої половин
H = H_BOT + H_TOP           # 25 мм загалом
WALL, FLOOR, ROOF = 2.0, 2.0, 2.0
R_CORNER = 9.0              # радіус вертикальних ребер
LIP = 1.2                   # висота замкового пояска
CLR = 0.2                   # зазор посадки для FDM

PCB_T = 1.6
PCB_Z = 11.0                # низ PCB
PCB_TOP = PCB_Z + PCB_T     # 12.6
PCB_W, PCB_L = W - 2 * WALL - 2 * 0.6, L - 2 * WALL - 2 * 0.6

BOSS = [(sx * 24.0, sy * 47.0) for sx in (-1, 1) for sy in (-1, 1)]

# Екран 2.0" IPS ST7789 240x320 (портрет)
DISP_PCB = (36.0, 54.0, 1.6)
DISP_GLASS = (34.6, 44.0, 2.2)
DISP_ACTIVE = (30.6, 40.8)
DISP_Y = 22.0               # центр екрана по Y
DISP_PCB_Z = 19.6           # низ плати екрана (на стійках-гребінці)

# Кнопки
BTN_ROW_Y = -17.0           # ряд ◀  OK  ▶
BTN_ROW_X = (-17.0, 0.0, 17.0)
BTN_TEST = (0.0, -36.0)     # велика кнопка TEST (go/no-go)
TACT_H = 5.0                # тактова кнопка 6x6x5

LED_XY = (24.0, 38.0)

# Порти
USBC = (9.2, 3.3, 7.5)      # ширина, висота, глибина гнізда USB-C


def rbox(x, y, z, r, center_z=False):
    b = cq.Workplane("XY").box(x, y, z, centered=(True, True, center_z))
    return b.edges("|Z").fillet(r) if r > 0 else b


# ============================================================ НИЖНІЙ КОРПУС
def bottom_shell():
    outer = rbox(W, L, H_BOT, R_CORNER).edges("<Z").fillet(2.5)
    inner = rbox(W - 2 * WALL, L - 2 * WALL, H_BOT, R_CORNER - WALL).translate((0, 0, FLOOR))
    s = outer.cut(inner)
    # замковий поясок (внутрішній бортик, заходить у верхню половину)
    lip_o = rbox(W - 2 * WALL + 1.6, L - 2 * WALL + 1.6, LIP, R_CORNER - WALL + 0.8).translate((0, 0, H_BOT))
    lip_i = rbox(W - 2 * WALL, L - 2 * WALL, LIP, R_CORNER - WALL).translate((0, 0, H_BOT))
    s = s.union(lip_o.cut(lip_i))
    # бобишки під гвинти M2.5 з потаєм знизу
    for (x, y) in BOSS:
        boss = cq.Workplane("XY").circle(3.4).extrude(PCB_Z - FLOOR).translate((x, y, FLOOR))
        s = s.union(boss)
        s = s.cut(cq.Workplane("XY").circle(1.35).extrude(H_BOT).translate((x, y, 0)))
        s = s.cut(cq.Workplane("XY").circle(2.6).extrude(2.6).translate((x, y, -0.01)))
    # ребра-напрямні для акумулятора
    for sx in (-1, 1):
        rib = cq.Workplane("XY").box(1.2, 30, 4, centered=(True, True, False)).translate((sx * 18.2, -8, FLOOR))
        s = s.union(rib)
    # отвори портів
    s = s.cut(port_cut_top()).cut(port_cut_bottom()).cut(side_cuts())
    # вушко для темляка
    s = s.cut(cq.Workplane("YZ").circle(1.6).extrude(20).translate((-W / 2 + 4, -L / 2 + 4, 0)).translate((0, 0, 6))) if False else s
    lan = cq.Workplane("XZ").center(-W / 2 + 6.5, 5.5).slot2D(7, 3, 0).extrude(-8).translate((0, -L / 2 - 1, 0))
    s = s.cut(lan)
    # гумові ніжки — заглиблення
    for (x, y) in [(-20, -40), (20, -40), (-20, 40), (20, 40)]:
        s = s.cut(cq.Workplane("XY").circle(4.1).extrude(0.85).translate((x, y, -0.01)))
    # вентиляційні щілини над зоною DC-DC
    for i in range(5):
        s = s.cut(cq.Workplane("XY").slot2D(14, 1.6, 0).extrude(FLOOR + 0.2).translate((14, -30 + i * 3.4, -0.1)))
    return s


# ============================================================ ВЕРХНІЙ КОРПУС
def top_shell():
    outer = rbox(W, L, H_TOP, R_CORNER).edges(">Z").fillet(3.0)
    inner = rbox(W - 2 * WALL, L - 2 * WALL, H_TOP - ROOF, R_CORNER - WALL)
    s = outer.cut(inner)
    # паз під поясок
    groove = rbox(W - 2 * WALL + 1.6 + 2 * CLR, L - 2 * WALL + 1.6 + 2 * CLR, LIP + CLR,
                  R_CORNER - WALL + 0.8 + CLR)
    s = s.cut(groove)
    s = s.translate((0, 0, H_BOT))
    top_z = H
    # вікно екрана з фаскою
    win = (cq.Workplane("XY").workplane(offset=top_z - ROOF - 0.1)
           .rect(DISP_ACTIVE[0] + 1.6, DISP_ACTIVE[1] + 1.6).extrude(ROOF + 0.2))
    s = s.cut(win.translate((0, DISP_Y + 2.5, 0)))
    cham = (cq.Workplane("XY").workplane(offset=top_z - 0.8)
            .rect(DISP_ACTIVE[0] + 1.6, DISP_ACTIVE[1] + 1.6)
            .workplane(offset=0.81).rect(DISP_ACTIVE[0] + 3.2, DISP_ACTIVE[1] + 3.2).loft())
    s = s.cut(cham.translate((0, DISP_Y + 2.5, 0)))
    # кишеня під скло екрана зсередини
    pocket = cq.Workplane("XY").box(DISP_GLASS[0] + 0.6, DISP_GLASS[1] + 0.6, 1.0, centered=(True, True, False))
    s = s.cut(pocket.translate((0, DISP_Y + 2.5, top_z - ROOF - 0.01)))
    # отвори кнопок
    for x in BTN_ROW_X:
        s = s.cut(cq.Workplane("XY").circle(5.3).extrude(10).translate((x, BTN_ROW_Y, top_z - 5)))
    s = s.cut(cq.Workplane("XY").circle(8.3).extrude(10).translate((BTN_TEST[0], BTN_TEST[1], top_z - 5)))
    # захисне кільце навколо TEST (щоб не натиснути випадково)
    ring = (cq.Workplane("XY").circle(11.5).circle(8.3).extrude(1.2).translate((BTN_TEST[0], BTN_TEST[1], top_z - 0.3)))
    s = s.union(ring)
    # світловод статус-LED
    s = s.cut(cq.Workplane("XY").circle(1.6).extrude(10).translate((LED_XY[0], LED_XY[1], top_z - 5)))
    # тиснений напис
    try:
        txt = (cq.Workplane("XY").workplane(offset=top_z - 0.5)
               .text("FC DOCTOR", 5.0, 0.6, fontPath=FONT, halign="center", valign="center", combine=False))
        s = s.cut(txt.translate((0, -48.5, 0)))
        for lbl, x in (("<", -17.0), ("OK", 0.0), (">", 17.0)):
            t = (cq.Workplane("XY").workplane(offset=top_z - 0.4)
                 .text(lbl, 3.2, 0.5, fontPath=FONT, halign="center", valign="center", combine=False))
            s = s.cut(t.translate((x, BTN_ROW_Y - 8.2, 0)))
    except Exception as e:  # шрифт може бути відсутній
        print("text skipped:", e)
    # гвинтові стійки (знизу закручуються саморізи M2.5 крізь PCB)
    for (x, y) in BOSS:
        post = cq.Workplane("XY").circle(3.0).extrude(top_z - ROOF - PCB_TOP).translate((x, y, PCB_TOP))
        post = post.cut(cq.Workplane("XY").circle(1.05).extrude(20).translate((x, y, PCB_TOP - 1)))
        s = s.union(post)
    s = s.cut(port_cut_top()).cut(port_cut_bottom()).cut(side_cuts())
    return s


def port_cut_top():
    """USB-C 'ДО ДРОНА' на верхньому торці + JST-GH UART поруч."""
    zc = PCB_TOP + USBC[1] / 2
    c = cq.Workplane("XZ").center(0, zc).slot2D(USBC[0] + 1.2, USBC[1] + 1.2, 0).extrude(-10).translate((-8, L / 2 - 4, 0))
    gh = cq.Workplane("XZ").center(0, PCB_TOP + 2.4).rect(9.0, 5.0).extrude(-10).translate((12, L / 2 - 4, 0))
    return c.union(gh)


def port_cut_bottom():
    """USB-C зарядка на нижньому торці."""
    zc = PCB_TOP + USBC[1] / 2
    return cq.Workplane("XZ").center(0, zc).slot2D(USBC[0] + 1.2, USBC[1] + 1.2, 0).extrude(10).translate((0, -L / 2 + 4, 0))


def side_cuts():
    """microSD (лівий бік) і перемикач живлення (правий бік)."""
    sd = cq.Workplane("YZ").center(9, PCB_TOP + 1.0).rect(13.0, 2.6).extrude(10).translate((-W / 2 - 2, 0, 0))
    sw = cq.Workplane("YZ").center(-8, PCB_TOP + 1.8).rect(9.0, 3.6).extrude(-10).translate((W / 2 + 2, 0, 0))
    return sd.union(sw)


# ============================================================ ЕЛЕКТРОНІКА
def main_pcb():
    p = cq.Workplane("XY").box(PCB_W, PCB_L, PCB_T, centered=(True, True, False)).edges("|Z").fillet(R_CORNER - WALL - 0.6)
    p = p.translate((0, 0, PCB_Z))
    for (x, y) in BOSS:
        p = p.cut(cq.Workplane("XY").circle(1.4).extrude(5).translate((x, y, PCB_Z - 1)))
        p = p.cut(cq.Workplane("XY").circle(3.6).extrude(5).translate((x, y, PCB_Z - 1))) if False else p
    return p


def comp(x, y, sx, sy, sz, z=None):
    z = PCB_TOP if z is None else z
    return cq.Workplane("XY").box(sx, sy, sz, centered=(True, True, False)).translate((x, y, z))


def electronics():
    """Повертає словник {назва: (тіло, колір)} для компонентів на PCB."""
    parts = {}
    # ESP32-S3-WROOM-1 N16R8 (18 x 25.5 x 3.1) + екран-кожух
    esp = comp(-12, 30, 18, 25.5, 0.8).union(comp(-12, 31.5, 15.8, 17.6, 3.1))
    parts["esp32s3"] = (esp, (0.75, 0.75, 0.78))
    # USB-C host ("до дрона") та USB-C зарядка
    usb_h = cq.Workplane("XZ").slot2D(USBC[0], USBC[1], 0).extrude(-USBC[2]).translate((-8, L / 2 - WALL - 0.2 - USBC[2], PCB_TOP + USBC[1] / 2))
    usb_c = cq.Workplane("XZ").slot2D(USBC[0], USBC[1], 0).extrude(USBC[2]).translate((0, -L / 2 + WALL + 0.2 + USBC[2], PCB_TOP + USBC[1] / 2))
    parts["usb_host"] = (usb_h, (0.82, 0.82, 0.85))
    parts["usb_charge"] = (usb_c, (0.82, 0.82, 0.85))
    # JST-GH 4P UART (ELRS/GPS passthrough)
    parts["jst_gh"] = (comp(12, L / 2 - WALL - 3.5, 8.0, 5.0, 4.3), (0.95, 0.95, 0.92))
    # microSD
    parts["microsd"] = (comp(-W / 2 + WALL + 7.5, 9, 14.5, 14.0, 1.9), (0.8, 0.8, 0.82))
    # Перемикач живлення
    parts["switch"] = (comp(W / 2 - WALL - 4, -8, 7.0, 8.6, 3.5), (0.2, 0.2, 0.22))
    # IP5306 (заряд + boost 5V 2.1A), INA219 (струм FC), TPS2553 (обмеження струму), дросель
    parts["ip5306"] = (comp(14, -28, 5, 5, 1.0), (0.1, 0.1, 0.1))
    parts["inductor"] = (comp(22, -28, 6, 6, 3.0), (0.25, 0.25, 0.27))
    parts["ina219"] = (comp(6, 40, 3, 3, 1.0), (0.1, 0.1, 0.1))
    parts["tps2553"] = (comp(0, 44, 3, 3, 1.0), (0.1, 0.1, 0.1))
    # П'єзобузер 9 мм
    parts["buzzer"] = (cq.Workplane("XY").circle(4.5).extrude(4.0).translate((-22, -6, PCB_TOP)), (0.1, 0.1, 0.1))
    # Тактові кнопки 6x6x5 (база + шток)
    sw = None
    for x in BTN_ROW_X:
        t = comp(x, BTN_ROW_Y, 6, 6, 3.5).union(cq.Workplane("XY").circle(1.75).extrude(TACT_H - 3.5).translate((x, BTN_ROW_Y, PCB_TOP + 3.5)))
        sw = t if sw is None else sw.union(t)
    t = comp(*BTN_TEST, 12, 12, 3.8).union(cq.Workplane("XY").circle(3.4).extrude(TACT_H - 3.8).translate((BTN_TEST[0], BTN_TEST[1], PCB_TOP + 3.8)))
    sw = sw.union(t)
    parts["tact_switches"] = (sw, (0.15, 0.15, 0.17))
    # Статус-LED RGB
    parts["led"] = (comp(*LED_XY, 2, 2, 0.9), (1.0, 1.0, 1.0))
    # Гребінка до модуля екрана
    parts["header"] = (comp(0, DISP_Y - DISP_PCB[1] / 2 + 3, 20.5, 2.5, DISP_PCB_Z - PCB_TOP), (0.08, 0.08, 0.08))
    return parts


def display():
    pcb = cq.Workplane("XY").box(*DISP_PCB, centered=(True, True, False)).translate((0, DISP_Y, DISP_PCB_Z))
    glass_z = DISP_PCB_Z + DISP_PCB[2]
    glass = cq.Workplane("XY").box(*DISP_GLASS, centered=(True, True, False)).translate((0, DISP_Y + 2.5, glass_z))
    active = cq.Workplane("XY").box(DISP_ACTIVE[0], DISP_ACTIVE[1], 0.05, centered=(True, True, False)).translate((0, DISP_Y + 2.5, glass_z + DISP_GLASS[2]))
    return pcb, glass, active


def battery():
    # LiPo 1S 803450 1500 мА·год, 50 x 34 x 8 мм
    return cq.Workplane("XY").box(34.0, 50.0, 8.0, centered=(True, True, False)).edges("|Y").fillet(2.0).translate((0, -8, FLOOR + 0.3))


def button_caps():
    caps = None
    top_z = H
    for x in BTN_ROW_X:
        c = (cq.Workplane("XY").circle(6.4).extrude(1.2)
             .faces(">Z").workplane().circle(4.9).extrude(top_z - (PCB_TOP + TACT_H) - 1.2 + 1.4)
             .faces(">Z").edges().fillet(1.0)
             .translate((x, BTN_ROW_Y, PCB_TOP + TACT_H)))
        caps = c if caps is None else caps.union(c)
    t = (cq.Workplane("XY").circle(10.0).extrude(1.2)
         .faces(">Z").workplane().circle(7.9).extrude(top_z - (PCB_TOP + TACT_H) - 1.2 + 0.6)
         .faces(">Z").edges().fillet(1.5)
         .translate((BTN_TEST[0], BTN_TEST[1], PCB_TOP + TACT_H)))
    return caps, t


def light_pipe():
    return cq.Workplane("XY").circle(1.5).extrude(H - PCB_TOP - 0.9 + 0.4).translate((LED_XY[0], LED_XY[1], PCB_TOP + 0.9))


def bumper():
    """TPU-бампер по периметру стику половин (друк TPU 95A)."""
    z0, h = H_BOT - 5.0, 10.0
    o = rbox(W + 3.6, L + 3.6, h, R_CORNER + 1.8).translate((0, 0, z0))
    i = rbox(W + 0.2, L + 0.2, h, R_CORNER + 0.1).translate((0, 0, z0))
    b = o.cut(i)
    b = b.cut(port_cut_top().translate((0, 2, 0))).cut(port_cut_top()).cut(port_cut_bottom()).cut(port_cut_bottom().translate((0, -2, 0)))
    b = b.cut(side_cuts()).cut(side_cuts().translate((2, 0, 0))).cut(side_cuts().translate((-2, 0, 0)))
    # збільшені вікна портів у бампері
    b = b.cut(cq.Workplane("XZ").center(-8, PCB_TOP + 1.65).rect(13, 7).extrude(-6).translate((0, L / 2 + 3, 0)))
    b = b.cut(cq.Workplane("XZ").center(12, PCB_TOP + 2.4).rect(11, 7).extrude(-6).translate((0, L / 2 + 3, 0)))
    b = b.cut(cq.Workplane("XZ").center(0, PCB_TOP + 1.65).rect(13, 7).extrude(6).translate((0, -L / 2 - 3, 0)))
    b = b.cut(cq.Workplane("YZ").center(9, PCB_TOP + 1.0).rect(16, 5).extrude(6).translate((-W / 2 - 3, 0, 0)))
    b = b.cut(cq.Workplane("YZ").center(-8, PCB_TOP + 1.8).rect(12, 6).extrude(-6).translate((W / 2 + 3, 0, 0)))
    return b


def screws():
    s = None
    for (x, y) in BOSS:
        sc = (cq.Workplane("XY").circle(2.3).extrude(1.6)
              .faces(">Z").workplane().circle(1.25).extrude(16.0)
              .translate((x, y, 0.6)))
        s = sc if s is None else s.union(sc)
    return s


def feet():
    f = None
    for (x, y) in [(-20, -40), (20, -40), (-20, 40), (20, 40)]:
        a = cq.Workplane("XY").circle(4.0).extrude(1.6).translate((x, y, -0.8))
        f = a if f is None else f.union(a)
    return f


# ============================================================ ЗБІРКА
# (назва, тіло, колір RGB, зсув у розібраному вигляді по Z, матеріал/примітка)
def build_parts():
    parts = []
    disp_pcb, glass, active = display()
    caps, test_cap = button_caps()
    parts.append(("bottom_shell", bottom_shell(), (0.16, 0.18, 0.20), -40, "PETG, друк"))
    parts.append(("feet", feet(), (0.05, 0.05, 0.05), -60, "силікон 8x1.6 мм"))
    parts.append(("screws", screws(), (0.55, 0.55, 0.58), -78, "M2.5x16 саморіз x4"))
    parts.append(("battery", battery(), (0.20, 0.42, 0.85), -18, "LiPo 1S 803450"))
    parts.append(("main_pcb", main_pcb(), (0.05, 0.38, 0.22), 0, "PCB 2 шари"))
    for name, (body, col) in electronics().items():
        parts.append((name, body, col, 0, "компонент PCB"))
    parts.append(("display_pcb", disp_pcb, (0.08, 0.12, 0.30), 22, "2.0\" IPS ST7789"))
    parts.append(("display_glass", glass, (0.04, 0.04, 0.05), 22, ""))
    parts.append(("display_active", active, (0.10, 0.55, 0.85), 22, ""))
    parts.append(("light_pipe", light_pipe(), (0.85, 0.95, 1.0), 38, "прозорий PETG"))
    parts.append(("button_caps", caps, (0.92, 0.92, 0.90), 46, "PETG"))
    parts.append(("test_cap", test_cap, (0.95, 0.45, 0.05), 46, "PETG помаранчевий"))
    parts.append(("top_shell", top_shell(), (0.22, 0.24, 0.27), 62, "PETG, друк"))
    parts.append(("bumper", bumper(), (0.95, 0.45, 0.05), 10, "TPU 95A"))
    return parts


PRINTED = {"bottom_shell", "top_shell", "button_caps", "test_cap", "light_pipe", "bumper"}

if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "step"), exist_ok=True)
    asm = cq.Assembly(name="fc_doctor")
    for name, body, col, dz, note in build_parts():
        cq.exporters.export(body, os.path.join(OUT, "stl", f"{name}.stl"), tolerance=0.05, angularTolerance=0.15)
        if name in PRINTED:
            cq.exporters.export(body, os.path.join(OUT, "step", f"{name}.step"))
        asm.add(body, name=name, color=cq.Color(*col))
    asm.export(os.path.join(OUT, "step", "fc_doctor_assembly.step"))
    print("ok")
