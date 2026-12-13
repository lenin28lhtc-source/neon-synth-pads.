import datetime
import json
import math
import os
import random
import pygame

from audio_engine import (
    abrir_carpeta_en_sistema,
    exportar_mezcla_wav_y_mp3,
    grabar_voz_corta,
    muestras_a_pygame_sound,
    render_sound_samples,
)
from music_analyzer import analizar_estilo_y_mood

FPS = 60
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRESETS_FILE = os.path.join(BASE_DIR, "presets.json")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")

pygame.mixer.pre_init(frequency=44100, size=-16, channels=1, buffer=512)
pygame.init()
pygame.mixer.set_num_channels(32)

info = pygame.display.Info()
mon_w = info.current_w if info.current_w > 0 else 1280
mon_h = info.current_h if info.current_h > 0 else 720

init_w = max(920, min(1240, int(mon_w * 0.82)))
init_h = max(650, min(820, int(mon_h * 0.88)))

screen = pygame.display.set_mode((init_w, init_h), pygame.RESIZABLE)
pygame.display.set_caption("NEON SYNTH PADS PRO — Visual Studio & Beat Maker")
clock = pygame.time.Clock()


def crear_fuentes(w: int, h: int):
    escala = max(0.8, min(1.3, min(w / 1140.0, h / 760.0)))
    return {
        "title": pygame.font.SysFont("segoeui", max(18, int(22 * escala)), bold=True),
        "sub": pygame.font.SysFont("segoeui", max(11, int(12 * escala))),
        "key": pygame.font.SysFont("segoeui", max(15, int(19 * escala)), bold=True),
        "label": pygame.font.SysFont("segoeui", max(10, int(12 * escala)), bold=True),
        "var": pygame.font.SysFont("segoeui", max(10, int(11 * escala)), bold=True),
        "hud": pygame.font.SysFont("segoeui", max(11, int(13 * escala)), bold=True),
        "beat": pygame.font.SysFont("segoeui", max(9, int(10 * escala)), bold=True),
        "panel": pygame.font.SysFont("segoeui", max(11, int(12 * escala)), bold=True),
        "btn": pygame.font.SysFont("segoeui", max(10, int(11 * escala)), bold=True),
        "small": pygame.font.SysFont("segoeui", max(10, int(11 * escala))),
    }


fuentes = crear_fuentes(init_w, init_h)


def color_contraste_texto(color_neon: tuple[int, int, int]) -> tuple[int, int, int]:
    """Devuelve un color de alto contraste (oscuro profundo o blanco brillante) según luminancia."""
    lum = 0.299 * color_neon[0] + 0.587 * color_neon[1] + 0.114 * color_neon[2]
    return (12, 15, 26) if lum > 155 else (248, 250, 255)


class AnimacionPad:
    def __init__(self, fx_type: str, x: int, y: int, color: tuple[int, int, int], escala: float = 1.0, pot: float = 1.0):
        self.fx_type = fx_type
        self.x = float(x)
        self.y = float(y)
        self.color = color
        self.escala = escala * max(0.75, min(1.35, 0.85 + 0.2 * pot))
        self.vida = 1.0
        self.rot = random.uniform(0, math.pi * 2)
        self.vel_rot = random.uniform(-4.0, 4.0)
        self.particulas = []

        if fx_type == "sparkles":
            for _ in range(18):
                ang = random.uniform(-math.pi * 0.92, -math.pi * 0.08)
                spd = random.uniform(2.5, 7.2) * self.escala
                self.particulas.append([self.x, self.y, math.cos(ang) * spd, math.sin(ang) * spd, max(2, int(3.5 * self.escala))])
        elif fx_type == "rays":
            for k in range(12):
                ang = (2.0 * math.pi * k) / 12.0
                self.particulas.append([ang, random.uniform(28.0, 56.0) * self.escala])
        elif fx_type == "nodes":
            for _ in range(7):
                ang = random.uniform(0, 2.0 * math.pi)
                dist = random.uniform(28.0, 88.0) * self.escala
                self.particulas.append([math.cos(ang) * dist, math.sin(ang) * dist, max(3, int(5 * self.escala))])

    def actualizar(self, dt: float):
        self.vida = max(0.0, self.vida - dt * 1.6)
        self.rot += self.vel_rot * dt
        if self.fx_type == "sparkles":
            for p in self.particulas:
                p[0] += p[2]
                p[1] += p[3]
                p[3] += 0.22 * self.escala

    def dibujar(self, surf: pygame.Surface):
        if self.vida <= 0:
            return
        alfa = int(225 * self.vida)
        cx, cy = int(self.x), int(self.y)
        prog = 1.0 - self.vida
        s = self.escala

        if self.fx_type == "shockwave":
            for mult, g in [(1.0, 4), (0.65, 2)]:
                r = max(6, int((18 + 115 * prog) * mult * s))
                capa = pygame.Surface((r * 2 + 12, r * 2 + 12), pygame.SRCALPHA)
                pygame.draw.circle(capa, (*self.color, alfa), (r + 6, r + 6), r, width=max(1, int(g * s)))
                surf.blit(capa, (cx - r - 6, cy - r - 6))
        elif self.fx_type == "laser":
            w_bar = max(24, int((45 + 190 * prog) * s))
            h_bar = max(3, int(12 * self.vida * s))
            capa = pygame.Surface((w_bar + 20, max(40, int(120 * s))), pygame.SRCALPHA)
            mid = capa.get_height() // 2
            pygame.draw.rect(capa, (*self.color, alfa), (10, mid - h_bar // 2, w_bar, h_bar), border_radius=6)
            surf.blit(capa, (cx - w_bar // 2 - 10, cy - mid))
        elif self.fx_type == "sparkles":
            for p in self.particulas:
                pygame.draw.circle(surf, self.color, (int(p[0]), int(p[1])), p[4])
                pygame.draw.circle(surf, (255, 255, 255), (int(p[0]), int(p[1])), max(1, p[4] // 2))
        elif self.fx_type == "rays":
            r_ext = max(12, int((24 + 100 * prog) * s))
            capa = pygame.Surface((r_ext * 2 + 20, r_ext * 2 + 20), pygame.SRCALPHA)
            mid = r_ext + 10
            for ang, largo in self.particulas:
                a = ang + self.rot * 0.35
                x1 = mid + math.cos(a) * ((14 + 32 * prog) * s)
                y1 = mid + math.sin(a) * ((14 + 32 * prog) * s)
                x2 = mid + math.cos(a) * ((14 + 32 * prog) * s + largo * self.vida)
                y2 = mid + math.sin(a) * ((14 + 32 * prog) * s + largo * self.vida)
                pygame.draw.line(capa, (*self.color, alfa), (x1, y1), (x2, y2), max(2, int(3 * s)))
            surf.blit(capa, (cx - mid, cy - mid))
        elif self.fx_type == "poly4":
            tam = max(10, int((20 + 82 * prog) * s))
            pts = [(cx + math.cos(self.rot + (math.pi / 2) * k) * tam, cy + math.sin(self.rot + (math.pi / 2) * k) * tam) for k in range(4)]
            pygame.draw.polygon(surf, self.color, pts, width=max(2, int(3 * s)))
        elif self.fx_type == "poly6":
            tam = max(10, int((18 + 78 * prog) * s))
            pts = [(cx + math.cos(self.rot * 0.5 + (math.pi / 3) * k) * tam, cy + math.sin(self.rot * 0.5 + (math.pi / 3) * k) * tam) for k in range(6)]
            pygame.draw.polygon(surf, self.color, pts, width=max(2, int(3 * s)))
        elif self.fx_type == "wave":
            amp = 20 * self.vida * s
            span = int(68 * s)
            pts = [(cx + dx, cy + math.sin(dx * 0.06 + prog * 12.0) * amp) for dx in range(-span, span + 1, 8)]
            if len(pts) > 1:
                pygame.draw.lines(surf, self.color, False, pts, max(2, int(3 * s)))
        elif self.fx_type == "cross":
            largo = max(10, int((18 + 88 * prog) * s))
            pygame.draw.line(surf, self.color, (cx - largo, cy), (cx + largo, cy), max(2, int(3 * s)))
            pygame.draw.line(surf, self.color, (cx, cy - largo), (cx, cy + largo), max(2, int(3 * s)))
        elif self.fx_type == "nodes":
            nodos = [(cx + dx * (0.3 + 0.75 * prog), cy + dy * (0.3 + 0.75 * prog), sz) for dx, dy, sz in self.particulas]
            for i in range(len(nodos)):
                x1, y1, sz = nodos[i]
                x2, y2, _ = nodos[(i + 1) % len(nodos)]
                pygame.draw.line(surf, self.color, (x1, y1), (x2, y2), 1)
                pygame.draw.circle(surf, self.color, (int(x1), int(y1)), max(2, int(sz * self.vida)))
        else:
            r = max(8, int((16 + 84 * prog) * s))
            pygame.draw.circle(surf, self.color, (cx, cy), r, width=max(2, int(3 * s)))


PADS_DEF = [
    {"tecla": pygame.K_1, "etiqueta": "1", "nombre": "KICK", "cat": "kick", "nota_id": None, "fx": "shockwave", "freq": 65.0, "dur": 0.28, "vol": 0.42, "color": (255, 64, 112)},
    {"tecla": pygame.K_2, "etiqueta": "2", "nombre": "SNARE", "cat": "snare", "nota_id": None, "fx": "laser", "freq": 190.0, "dur": 0.18, "vol": 0.35, "color": (255, 154, 24)},
    {"tecla": pygame.K_3, "etiqueta": "3", "nombre": "HI-HAT", "cat": "hat", "nota_id": None, "fx": "sparkles", "freq": 8500.0, "dur": 0.08, "vol": 0.38, "color": (255, 226, 62)},
    {"tecla": pygame.K_4, "etiqueta": "4", "nombre": "CRASH", "cat": "crash", "nota_id": None, "fx": "rays", "freq": 7200.0, "dur": 0.42, "vol": 0.30, "color": (56, 242, 158)},
    {"tecla": pygame.K_q, "etiqueta": "Q", "nombre": "C4", "cat": "synth", "nota_id": "C", "fx": "poly4", "freq": 261.63, "dur": 0.34, "vol": 0.28, "color": (24, 214, 255)},
    {"tecla": pygame.K_w, "etiqueta": "W", "nombre": "D4", "cat": "synth", "nota_id": "D", "fx": "poly6", "freq": 293.66, "dur": 0.34, "vol": 0.28, "color": (106, 152, 255)},
    {"tecla": pygame.K_e, "etiqueta": "E", "nombre": "E4", "cat": "synth", "nota_id": "E", "fx": "circle", "freq": 329.63, "dur": 0.34, "vol": 0.28, "color": (186, 108, 255)},
    {"tecla": pygame.K_r, "etiqueta": "R", "nombre": "G4", "cat": "synth", "nota_id": "G", "fx": "wave", "freq": 392.00, "dur": 0.34, "vol": 0.28, "color": (255, 96, 214)},
    {"tecla": pygame.K_a, "etiqueta": "A", "nombre": "A4", "cat": "lead", "nota_id": "A", "fx": "cross", "freq": 440.00, "dur": 0.28, "vol": 0.24, "color": (48, 245, 220)},
    {"tecla": pygame.K_s, "etiqueta": "S", "nombre": "B4", "cat": "lead", "nota_id": "B", "fx": "circle", "freq": 493.88, "dur": 0.28, "vol": 0.24, "color": (154, 255, 78)},
    {"tecla": pygame.K_d, "etiqueta": "D", "nombre": "C5", "cat": "lead", "nota_id": "C", "fx": "nodes", "freq": 523.25, "dur": 0.28, "vol": 0.24, "color": (255, 124, 174)},
    {"tecla": pygame.K_f, "etiqueta": "F", "nombre": "E5", "cat": "lead", "nota_id": "E", "fx": "poly4", "freq": 659.25, "dur": 0.28, "vol": 0.24, "color": (132, 208, 255)},
]

pads = []
for cfg in PADS_DEF:
    var_nombre, muestras = render_sound_samples(
        cfg["cat"], 0, cfg["freq"], cfg["dur"], cfg["vol"], potencia=1.0
    )
    pads.append({
        **cfg,
        "var_idx": 0,
        "var_nombre": var_nombre,
        "vol_mult": 1.0,
        "potencia": 1.0,
        "muestras": muestras,
        "sonido": muestras_a_pygame_sound(muestras),
        "rect": pygame.Rect(0, 0, 120, 90),
        "btn_prev": pygame.Rect(0, 0, 22, 20),
        "btn_next": pygame.Rect(0, 0, 22, 20),
        "brillo": 0.0,
    })


def actualizar_audio_pad(idx: int):
    p = pads[idx]
    nombre_v, muestras = render_sound_samples(
        p["cat"],
        p["var_idx"],
        p["freq"],
        p["dur"],
        p["vol"] * p["vol_mult"],
        potencia=p["potencia"],
    )
    p["var_nombre"] = nombre_v
    p["muestras"] = muestras
    p["sonido"] = muestras_a_pygame_sound(muestras)


# --- Ritmo, Compás (2, 4, 8) y Secuenciador ---
COMPASES = [2, 4, 8]
compas_idx = 1  # 4 tiempos
SUBDIV = 4  # 4 espacios por tiempo -> 2:8, 4:16, 8:32
bpm = 120
loop_activo = False
paso_actual = 0
acum_tiempo = 0.0
pad_sel = 0

secuencia = [[False for _ in range(16)] for _ in range(len(pads))]
# Ritmo base inicial
secuencia[0][0] = True
secuencia[0][8] = True
secuencia[1][4] = True
secuencia[1][12] = True
for s in range(0, 16, 2):
    secuencia[2][s] = True


def total_espacios() -> int:
    return COMPASES[compas_idx] * SUBDIV


def redimensionar_secuencia(nuevo_total: int):
    global secuencia, paso_actual
    nueva = []
    for fila in secuencia:
        if len(fila) >= nuevo_total:
            nueva.append(fila[:nuevo_total])
        else:
            nueva.append(fila + [False] * (nuevo_total - len(fila)))
    secuencia = nueva
    if paso_actual >= nuevo_total:
        paso_actual = 0


def aplicar_patron_rapido(estilo: str):
    """Permite agregar/cargar un patrón base rápido (Techno, Reggaetón o Trap) sin cerrarse."""
    n = total_espacios()
    for fila in secuencia:
        for i in range(n):
            fila[i] = False
    if estilo == "techno":
        for i in range(0, n, 4):
            secuencia[0][i] = True
        for i in range(2, n, 4):
            secuencia[2][i] = True
        for i in range(4, n, 8):
            secuencia[1][i] = True
    elif estilo == "reggaeton":
        for i in range(0, n, 4):
            secuencia[0][i] = True
        for i in range(3, n, 8):
            secuencia[1][i] = True
        if n >= 7:
            secuencia[1][6] = True
        for i in range(0, n, 2):
            secuencia[2][i] = True
    elif estilo == "trap":
        secuencia[0][0] = True
        if n >= 11:
            secuencia[0][10] = True
        for i in range(4, n, 8):
            secuencia[1][i] = True
        for i in range(0, n):
            secuencia[2][i] = True


def guardar_preset() -> str:
    datos = {
        "fecha": datetime.datetime.now().isoformat(timespec="seconds"),
        "bpm": bpm,
        "compas": COMPASES[compas_idx],
        "secuencia": secuencia,
        "pads": [
            {
                "nombre": p["nombre"],
                "var_idx": p["var_idx"],
                "vol_mult": round(p["vol_mult"], 2),
                "potencia": round(p["potencia"], 2),
            }
            for p in pads
        ],
    }
    lista = []
    if os.path.exists(PRESETS_FILE):
        try:
            with open(PRESETS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    lista = data
        except Exception:
            lista = []
    lista.append(datos)
    with open(PRESETS_FILE, "w", encoding="utf-8") as f:
        json.dump(lista, f, indent=2, ensure_ascii=False)
    return f"Guardado preset #{len(lista)} en presets.json"


# --- Layout y botones ---
layout = {}
btns = {}
mostrar_guia = False
mensaje_ui = "Listo • Usa < > en cada pad para cambiar tipo de sonido • Tiempos: 2 / 4 / 8"


def recalcular_layout(w: int, h: int):
    global fuentes, layout, btns
    fuentes = crear_fuentes(w, h)
    mx = max(18, int(w * 0.03))
    mt = max(10, int(h * 0.015))
    mb = max(10, int(h * 0.015))

    header_h = fuentes["title"].get_height() + fuentes["sub"].get_height() + 6
    studio_h = max(78, min(98, int(h * 0.13)))
    gap_y = max(8, int(h * 0.012))
    gap_x = max(10, int(w * 0.014))

    n_steps = total_espacios()
    alto_util = max(380, h - mt - mb - header_h - studio_h - gap_y * 2)
    alto_seq = max(145, min(230, int(alto_util * 0.34)))
    cab_seq_h = fuentes["hud"].get_height() + fuentes["beat"].get_height() + 8
    alto_pads = max(140, alto_util - alto_seq - cab_seq_h - gap_y)

    ancho_pad = max(90, (w - mx * 2 - gap_x * 3) // 4)
    alto_pad = max(52, (alto_pads - gap_y * 2) // 3)
    y_pads = mt + header_h + gap_y

    for idx, p in enumerate(pads):
        fila = idx // 4
        col = idx % 4
        px = mx + col * (ancho_pad + gap_x)
        py = y_pads + fila * (alto_pad + gap_y)
        r = pygame.Rect(px, py, ancho_pad, alto_pad)
        p["rect"] = r
        p["btn_prev"] = pygame.Rect(r.right - 52, r.y + 8, 20, 20)
        p["btn_next"] = pygame.Rect(r.right - 28, r.y + 8, 20, 20)

    y_studio = y_pads + 3 * alto_pad + 2 * gap_y + gap_y
    y_seq = y_studio + studio_h + cab_seq_h + gap_y
    seq_w = max(260, w - mx * 2)
    gx = 2 if n_steps >= 32 else (3 if n_steps >= 16 else 4)
    cw = max(5.0, (seq_w - (n_steps - 1) * gx) / n_steps)
    gy = 2
    ch = max(7, (alto_seq - cab_seq_h - (len(pads) - 1) * gy) // len(pads))

    btn_h = max(22, min(26, studio_h // 3))
    by = y_studio + studio_h - btn_h - 8
    bx = mx + 10

    btns = {
        "vol_menos": pygame.Rect(bx, by, 44, btn_h),
        "vol_mas": pygame.Rect(bx + 48, by, 44, btn_h),
        "pot_menos": pygame.Rect(bx + 100, by, 44, btn_h),
        "pot_mas": pygame.Rect(bx + 148, by, 44, btn_h),
        "voz": pygame.Rect(bx + 200, by, 72, btn_h),
        "guia": pygame.Rect(w - mx - 10 - 356, by, 54, btn_h),
        "compas": pygame.Rect(w - mx - 10 - 296, by, 86, btn_h),
        "guardar": pygame.Rect(w - mx - 10 - 204, by, 68, btn_h),
        "export": pygame.Rect(w - mx - 10 - 130, by, 120, btn_h),
    }

    escala_fx = max(0.65, min(1.25, min(ancho_pad / 205.0, alto_pad / 118.0)))
    layout = {
        "mx": mx,
        "mt": mt,
        "sub_y": mt + fuentes["title"].get_height() + 2,
        "sx": mx,
        "sy": y_studio,
        "sw": w - mx * 2,
        "sh": studio_h,
        "seq_x": mx,
        "seq_y": y_seq,
        "cw": cw,
        "ch": ch,
        "gx": gx,
        "gy": gy,
        "escala_fx": escala_fx,
    }


recalcular_layout(init_w, init_h)

animaciones: list[AnimacionPad] = []
pulso_fondo = 0.0
pantalla_completa = False
tiempo_global = 0.0


def disparar_pad(idx: int, registrar: bool = True, seleccionar: bool = True):
    global pulso_fondo, pad_sel
    if seleccionar:
        pad_sel = idx
    p = pads[idx]
    p["sonido"].play()
    p["brillo"] = 1.0
    pulso_fondo = min(0.35, pulso_fondo + 0.12)
    cx, cy = p["rect"].center
    animaciones.append(AnimacionPad(p["fx"], cx, cy, p["color"], layout.get("escala_fx", 1.0), p["potencia"]))
    if registrar and loop_activo:
        secuencia[idx][paso_actual] = True


def cambiar_compas():
    global compas_idx
    compas_idx = (compas_idx + 1) % len(COMPASES)
    redimensionar_secuencia(total_espacios())
    recalcular_layout(*screen.get_size())


def ejecutar_exportacion():
    global mensaje_ui
    mensaje_ui = "Exportando..."
    screen.fill((12, 15, 28))
    aviso = fuentes["title"].render("EXPORTANDO AUDIO (WAV / MP3)...", True, (48, 245, 220))
    screen.blit(aviso, (screen.get_width() // 2 - aviso.get_width() // 2, screen.get_height() // 2))
    pygame.display.flip()

    _, msg, carpeta = exportar_mezcla_wav_y_mp3(
        EXPORTS_DIR,
        pads,
        secuencia,
        total_espacios(),
        bpm,
        SUBDIV,
        exportar_mp3=True,
    )
    mensaje_ui = msg
    abrir_carpeta_en_sistema(carpeta)


ejecutando = True
while ejecutando:
    dt = clock.tick(FPS) / 1000.0
    tiempo_global += dt
    n_steps = total_espacios()

    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            ejecutando = False

        elif evento.type == pygame.VIDEORESIZE:
            if not pantalla_completa:
                screen = pygame.display.set_mode((max(880, evento.w), max(620, evento.h)), pygame.RESIZABLE)
            recalcular_layout(*screen.get_size())

        elif evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                if mostrar_guia:
                    mostrar_guia = False
                else:
                    ejecutando = False
            elif evento.key == pygame.K_F1:
                mostrar_guia = not mostrar_guia
            elif evento.key == pygame.K_F11:
                pantalla_completa = not pantalla_completa
                if pantalla_completa:
                    screen = pygame.display.set_mode((mon_w, mon_h), pygame.NOFRAME)
                else:
                    screen = pygame.display.set_mode((init_w, init_h), pygame.RESIZABLE)
                recalcular_layout(*screen.get_size())
            elif evento.key == pygame.K_SPACE:
                loop_activo = not loop_activo
                acum_tiempo = 0.0
            elif evento.key == pygame.K_c:
                secuencia = [[False for _ in range(n_steps)] for _ in range(len(pads))]
                mensaje_ui = "Secuencia limpiada"
            elif evento.key == pygame.K_UP:
                bpm = min(180, bpm + 5)
            elif evento.key == pygame.K_DOWN:
                bpm = max(60, bpm - 5)
            elif evento.key == pygame.K_t:
                # Cambia compás 2/4 -> 4/4 -> 8/4 sin disparar pads ni cerrar
                cambiar_compas()
                mensaje_ui = f"Compás: {COMPASES[compas_idx]}/4 ({total_espacios()} espacios)"
            elif evento.key == pygame.K_g:
                mensaje_ui = guardar_preset()
            elif evento.key == pygame.K_x:
                ejecutar_exportacion()
            elif evento.key == pygame.K_1:
                disparar_pad(0, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_2:
                disparar_pad(1, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_3:
                disparar_pad(2, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_4:
                disparar_pad(3, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_q:
                disparar_pad(4, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_w:
                disparar_pad(5, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_e:
                disparar_pad(6, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_r:
                disparar_pad(7, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_a:
                disparar_pad(8, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_s:
                disparar_pad(9, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_d:
                disparar_pad(10, registrar=True, seleccionar=True)
            elif evento.key == pygame.K_f:
                disparar_pad(11, registrar=True, seleccionar=True)

        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            mx, my = evento.pos
            if mostrar_guia:
                mostrar_guia = False
                continue

            if btns["vol_menos"].collidepoint((mx, my)):
                pads[pad_sel]["vol_mult"] = max(0.1, round(pads[pad_sel]["vol_mult"] - 0.15, 2))
                actualizar_audio_pad(pad_sel)
                mensaje_ui = f"{pads[pad_sel]['nombre']} volumen: {pads[pad_sel]['vol_mult']:.2f}x"
            elif btns["vol_mas"].collidepoint((mx, my)):
                pads[pad_sel]["vol_mult"] = min(2.0, round(pads[pad_sel]["vol_mult"] + 0.15, 2))
                actualizar_audio_pad(pad_sel)
                mensaje_ui = f"{pads[pad_sel]['nombre']} volumen: {pads[pad_sel]['vol_mult']:.2f}x"
            elif btns["pot_menos"].collidepoint((mx, my)):
                pads[pad_sel]["potencia"] = max(0.3, round(pads[pad_sel]["potencia"] - 0.15, 2))
                actualizar_audio_pad(pad_sel)
                mensaje_ui = f"{pads[pad_sel]['nombre']} potencia/FX: {pads[pad_sel]['potencia']:.2f}x"
            elif btns["pot_mas"].collidepoint((mx, my)):
                pads[pad_sel]["potencia"] = min(2.0, round(pads[pad_sel]["potencia"] + 0.15, 2))
                actualizar_audio_pad(pad_sel)
                mensaje_ui = f"{pads[pad_sel]['nombre']} potencia/FX: {pads[pad_sel]['potencia']:.2f}x"
            elif btns["voz"].collidepoint((mx, my)):
                mensaje_ui = "Grabando voz/sonido (2.0s)..."
                ok_v, msg_v, muestras_v = grabar_voz_corta(2.0)
                if ok_v and muestras_v:
                    pads[pad_sel]["var_nombre"] = "Voz Grabada"
                    pads[pad_sel]["muestras"] = muestras_v
                    pads[pad_sel]["sonido"] = muestras_a_pygame_sound(muestras_v)
                mensaje_ui = msg_v
            elif btns["guia"].collidepoint((mx, my)):
                mostrar_guia = True
            elif btns["compas"].collidepoint((mx, my)):
                cambiar_compas()
                mensaje_ui = f"Compás: {COMPASES[compas_idx]}/4 ({total_espacios()} espacios)"
            elif btns["guardar"].collidepoint((mx, my)):
                mensaje_ui = guardar_preset()
            elif btns["export"].collidepoint((mx, my)):
                ejecutar_exportacion()
            else:
                # Flechas < y > en cada pad o clic en el pad
                clic_algo = False
                for idx, p in enumerate(pads):
                    if p["btn_prev"].collidepoint((mx, my)):
                        p["var_idx"] = (p["var_idx"] - 1) % 4
                        pad_sel = idx
                        actualizar_audio_pad(idx)
                        p["sonido"].play()
                        mensaje_ui = f"{p['nombre']} -> {p['var_nombre']}"
                        clic_algo = True
                        break
                    if p["btn_next"].collidepoint((mx, my)):
                        p["var_idx"] = (p["var_idx"] + 1) % 4
                        pad_sel = idx
                        actualizar_audio_pad(idx)
                        p["sonido"].play()
                        mensaje_ui = f"{p['nombre']} -> {p['var_nombre']}"
                        clic_algo = True
                        break
                    if p["rect"].collidepoint((mx, my)):
                        disparar_pad(idx, registrar=True, seleccionar=True)
                        clic_algo = True
                        break

                if not clic_algo:
                    seq_x = layout["seq_x"]
                    seq_y = layout["seq_y"]
                    cw = layout["cw"]
                    ch = layout["ch"]
                    gx = layout["gx"]
                    gy = layout["gy"]
                    for p_idx in range(len(pads)):
                        fila_y = seq_y + p_idx * (ch + gy)
                        for step in range(n_steps):
                            cx_s = seq_x + step * (cw + gx)
                            r_s = pygame.Rect(int(cx_s), fila_y, int(cw), ch)
                            if r_s.collidepoint((mx, my)):
                                secuencia[p_idx][step] = not secuencia[p_idx][step]
                                break

    if loop_activo:
        dur_paso = 60.0 / bpm / SUBDIV
        acum_tiempo += dt
        while acum_tiempo >= dur_paso:
            acum_tiempo -= dur_paso
            paso_actual = (paso_actual + 1) % n_steps
            for p_idx in range(len(pads)):
                if secuencia[p_idx][paso_actual]:
                    disparar_pad(p_idx, registrar=False, seleccionar=False)

    # --- Escena de fondo neón animada ---
    w_act, h_act = screen.get_size()
    r_bg = min(45, int(11 + 24 * pulso_fondo))
    g_bg = min(45, int(14 + 20 * pulso_fondo))
    b_bg = min(68, int(26 + 34 * pulso_fondo))
    screen.fill((r_bg, g_bg, b_bg))
    pulso_fondo = max(0.0, pulso_fondo - dt * 1.4)

    # Rejilla sutil con pulso rítmico
    paso_grid = 48
    onda_grid = 0.5 + 0.5 * math.sin(tiempo_global * 2.2)
    col_grid = (22, 28 + int(10 * onda_grid), 48 + int(14 * onda_grid))
    for gx_line in range(0, w_act, paso_grid):
        pygame.draw.line(screen, col_grid, (gx_line, 0), (gx_line, h_act), 1)
    for gy_line in range(0, h_act, paso_grid):
        pygame.draw.line(screen, col_grid, (0, gy_line), (w_act, gy_line), 1)

    # Encabezado
    estado_loop = "ON" if loop_activo else "OFF"
    sub_txt = (
        f"[1-4] Ritmo/Platillos • [Q-R / A-F] Notas • [ESPACIO] Loop: {estado_loop} • "
        f"[↑/↓] BPM: {bpm} • [T] Compás: {COMPASES[compas_idx]}/4 • [G] Guardar • [X] Export • [F1] Guía"
    )
    screen.blit(fuentes["title"].render("NEON SYNTH PADS PRO", True, (248, 250, 255)), (layout["mx"], layout["mt"]))
    screen.blit(fuentes["sub"].render(sub_txt, True, (175, 190, 224)), (layout["mx"], layout["sub_y"]))

    # Animaciones detrás de pads
    for anim in animaciones[:]:
        anim.actualizar(dt)
        anim.dibujar(screen)
        if anim.vida <= 0:
            animaciones.remove(anim)

    # Dibujar pads con flechas < y > y alto contraste
    for idx, p in enumerate(pads):
        rect = p["rect"]
        color = p["color"]
        brillo = p["brillo"]
        p["brillo"] = max(0.0, brillo - dt * 3.2)

        fill_r = min(255, int(22 + color[0] * 0.42 * brillo))
        fill_g = min(255, int(25 + color[1] * 0.42 * brillo))
        fill_b = min(255, int(40 + color[2] * 0.42 * brillo))

        pygame.draw.rect(screen, (fill_r, fill_g, fill_b), rect, border_radius=12)
        es_sel = idx == pad_sel
        pygame.draw.rect(screen, color, rect, width=4 if (brillo > 0.15 or es_sel) else 2, border_radius=12)

        pad_x = max(8, int(rect.width * 0.06))
        pad_y = max(6, int(rect.height * 0.08))

        # Badge de tecla con contraste real
        badge_r = pygame.Rect(rect.x + pad_x, rect.y + pad_y, 28, 24)
        pygame.draw.rect(screen, color, badge_r, border_radius=6)
        txt_k = fuentes["key"].render(p["etiqueta"], True, color_contraste_texto(color))
        screen.blit(txt_k, (badge_r.centerx - txt_k.get_width() // 2, badge_r.centery - txt_k.get_height() // 2))

        # Flechas < y > para cambiar tipo de sonido en el mismo pad
        for flecha_rect, simbolo in [(p["btn_prev"], "<"), (p["btn_next"], ">")]:
            pygame.draw.rect(screen, (16, 20, 34), flecha_rect, border_radius=5)
            pygame.draw.rect(screen, color, flecha_rect, width=1, border_radius=5)
            f_s = fuentes["btn"].render(simbolo, True, (248, 250, 255))
            screen.blit(f_s, (flecha_rect.centerx - f_s.get_width() // 2, flecha_rect.centery - f_s.get_height() // 2))

        info_pad = f"{p['nombre']} • {p['var_nombre']} (v{p['vol_mult']:.1f} p{p['potencia']:.1f})"
        lbl_s = fuentes["label"].render(info_pad, True, (242, 246, 255))
        screen.blit(lbl_s, (rect.x + pad_x, rect.bottom - lbl_s.get_height() - pad_y))

    # --- Panel de Estudio: Regulación, Estilo & Mood, Guardar, Voz y Exportar ---
    sx, sy, sw, sh = layout["sx"], layout["sy"], layout["sw"], layout["sh"]
    pygame.draw.rect(screen, (18, 22, 36), (sx, sy, sw, sh), border_radius=12)
    pygame.draw.rect(screen, (72, 92, 138), (sx, sy, sw, sh), width=1, border_radius=12)

    p_act = pads[pad_sel]
    estilo_det, mood_det = analizar_estilo_y_mood(pads, secuencia, n_steps, COMPASES[compas_idx], bpm)

    linea1_izq = (
        f"PAD: {p_act['nombre']} [{p_act['var_nombre']}]  |  "
        f"Vol: {p_act['vol_mult']:.2f}x  |  Potencia/FX: {p_act['potencia']:.2f}x"
    )
    linea1_der = f"ESTILO: {estilo_det}   •   MOOD: {mood_det}"

    screen.blit(fuentes["panel"].render(linea1_izq, True, p_act["color"]), (sx + 10, sy + 7))
    r_der = fuentes["panel"].render(linea1_der, True, (90, 245, 198))
    screen.blit(r_der, (sx + sw - r_der.get_width() - 10, sy + 7))

    screen.blit(fuentes["small"].render(mensaje_ui, True, (215, 224, 245)), (sx + 10, sy + 27))

    textos_btns = [
        ("vol_menos", "Vol -"),
        ("vol_mas", "Vol +"),
        ("pot_menos", "FX -"),
        ("pot_mas", "FX +"),
        ("voz", "Grabar Voz"),
        ("guia", "Guía"),
        ("compas", f"{COMPASES[compas_idx]}/4 Tiempos"),
        ("guardar", "Guardar"),
        ("export", "Export WAV/MP3"),
    ]
    for b_key, b_txt in textos_btns:
        rb = btns[b_key]
        pygame.draw.rect(screen, (30, 38, 62), rb, border_radius=6)
        pygame.draw.rect(screen, (118, 142, 196), rb, width=1, border_radius=6)
        ts = fuentes["btn"].render(b_txt, True, (248, 250, 255))
        screen.blit(ts, (rb.centerx - ts.get_width() // 2, rb.centery - ts.get_height() // 2))

    # --- Secuenciador con tiempos visibles ---
    seq_x = layout["seq_x"]
    seq_y = layout["seq_y"]
    cw = layout["cw"]
    ch = layout["ch"]
    gx = layout["gx"]
    gy = layout["gy"]

    cab_seq = fuentes["hud"].render(
        f"RITMO & TIEMPOS ({COMPASES[compas_idx]} TIEMPOS • {n_steps} ESPACIOS — clic en celdas para armar tu ritmo)",
        True,
        (225, 234, 252),
    )
    screen.blit(cab_seq, (seq_x, seq_y - fuentes["hud"].get_height() - fuentes["beat"].get_height() - 6))

    beat_y = seq_y - fuentes["beat"].get_height() - 2
    for step in range(n_steps):
        cx_s = seq_x + step * (cw + gx)
        if step % SUBDIV == 0:
            t_num = (step // SUBDIV) + 1
            lt = fuentes["beat"].render(f"T{t_num}", True, (255, 224, 92))
            screen.blit(lt, (int(cx_s), beat_y))
        elif n_steps <= 16:
            sub_n = (step % SUBDIV) + 1
            ls = fuentes["beat"].render(f".{sub_n}", True, (145, 162, 198))
            screen.blit(ls, (int(cx_s), beat_y))

    for p_idx, p in enumerate(pads):
        fila_y = seq_y + p_idx * (ch + gy)
        for step in range(n_steps):
            cx_s = seq_x + step * (cw + gx)
            activa = secuencia[p_idx][step]
            es_cur = loop_activo and (step == paso_actual)
            if activa:
                c_cel = p["color"]
            elif es_cur:
                c_cel = (95, 112, 152)
            else:
                c_cel = (28, 34, 52)
            pygame.draw.rect(screen, c_cel, (int(cx_s), fila_y, int(cw), ch), border_radius=3)

    # --- Modal de Guía ---
    if mostrar_guia:
        velo = pygame.Surface((w_act, h_act), pygame.SRCALPHA)
        velo.fill((8, 10, 20, 215))
        screen.blit(velo, (0, 0))

        gw, gh = min(760, w_act - 60), min(460, h_act - 60)
        gx_m, gy_m = (w_act - gw) // 2, (h_act - gh) // 2
        pygame.draw.rect(screen, (20, 26, 44), (gx_m, gy_m, gw, gh), border_radius=14)
        pygame.draw.rect(screen, (48, 245, 220), (gx_m, gy_m, gw, gh), width=2, border_radius=14)

        lineas_guia = [
            ("GUÍA RÁPIDA — NEON SYNTH PADS PRO", (48, 245, 220)),
            ("• Teclas 1-4: Kick, Snare, Hi-Hat y Crash. Teclas Q-R / A-F: notas melódicas.", (245, 248, 255)),
            ("• Flechas < y > en cada pad: cambian el tipo de sonido (ej. Techno, Reggaetón, Trap).", (245, 248, 255)),
            ("• Vol -/+ y FX -/+: regulan volumen y potencia/brillo del pad seleccionado.", (245, 248, 255)),
            ("• T o botón Tiempos: alterna compases de 2/4, 4/4 y 8/4 mostrando T1, T2... en la grilla.", (245, 248, 255)),
            ("• ESPACIO: inicia/pausa el loop y graba en vivo lo que toques. ↑/↓ ajusta BPM.", (245, 248, 255)),
            ("• Panel central: muestra en vivo el ESTILO y el MOOD detectado según tu ritmo y notas.", (245, 248, 255)),
            ("• Guardar (G) guarda en presets.json; Export WAV/MP3 (X) exporta y abre la carpeta.", (245, 248, 255)),
            ("Haz clic o presiona ESC / F1 para cerrar esta guía.", (255, 224, 92)),
        ]
        yy = gy_m + 22
        for txt_g, col_g in lineas_guia:
            surf_g = fuentes["panel"].render(txt_g, True, col_g)
            screen.blit(surf_g, (gx_m + 24, yy))
            yy += surf_g.get_height() + 14

    pygame.display.flip()

pygame.quit()