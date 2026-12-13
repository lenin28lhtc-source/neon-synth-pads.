import array
import datetime
import math
import os
import random
import shutil
import subprocess
import wave
import pygame

SAMPLE_RATE = 44100


def _envolvente(i: int, total: int, ataque_s: float = 0.005, dec_pow: float = 1.6) -> float:
    t = i / SAMPLE_RATE
    prog = min(1.0, i / max(1, total))
    ataque = min(1.0, t / max(0.0005, ataque_s))
    dec = max(0.0, (1.0 - prog) ** dec_pow)
    return ataque * dec


def render_sound_samples(
    categoria: str,
    variante_idx: int = 0,
    freq: float = 261.63,
    duracion: float = 0.28,
    volumen: float = 0.35,
    potencia: float = 1.0,
) -> tuple[str, list[int]]:
    """
    # Devuelve (nombre_variante, lista_muestras_pcm16).
    Soporta múltiples variantes por categoría con flechas < y >.
    """
    pot = max(0.25, min(2.2, potencia))
    vol = max(0.0, min(0.9, volumen))
    n = max(1, int(SAMPLE_RATE * duracion))

    variantes_kick = ["Kick Techno", "Kick Reggaetón", "Kick Trap 808", "Kick Punch"]
    variantes_snare = ["Snare Crisp", "Snare Clap", "Snare Rim"]
    variantes_hat = ["Hi-Hat Tight", "Hi-Hat Bright", "Hi-Hat Open"]
    variantes_crash = ["Crash Shimmer", "Crash Splash"]
    variantes_synth = ["Synth Warm", "Synth Melancholic", "Synth Pluck"]
    variantes_lead = ["Lead Saw", "Lead Neon"]

    if categoria == "kick":
        nombre = variantes_kick[variante_idx % len(variantes_kick)]
        k_idx = variante_idx % len(variantes_kick)
    elif categoria == "snare":
        nombre = variantes_snare[variante_idx % len(variantes_snare)]
        k_idx = variante_idx % len(variantes_snare)
    elif categoria == "hat":
        nombre = variantes_hat[variante_idx % len(variantes_hat)]
        k_idx = variante_idx % len(variantes_hat)
    elif categoria == "crash":
        nombre = variantes_crash[variante_idx % len(variantes_crash)]
        k_idx = variante_idx % len(variantes_crash)
    elif categoria == "lead":
        nombre = variantes_lead[variante_idx % len(variantes_lead)]
        k_idx = variante_idx % len(variantes_lead)
    else:
        nombre = variantes_synth[variante_idx % len(variantes_synth)]
        k_idx = variante_idx % len(variantes_synth)

    fase = 0.0
    hp_prev_x = 0.0
    hp_prev_y = 0.0
    muestras: list[int] = []

    for i in range(n):
        t = i / SAMPLE_RATE
        prog = i / max(1, n)

        if categoria == "kick":
            if k_idx == 0:  # Techno: golpe seco y firme
                env = _envolvente(i, n, 0.004, 1.5 / max(0.6, pot * 0.8))
                f = 150.0 * math.exp(-t * 14.0) + 45.0
                fase += 2.0 * math.pi * f / SAMPLE_RATE
                s = math.tanh(math.sin(fase) * (1.2 + 0.6 * pot))
            elif k_idx == 1:  # Reggaetón: grave redondo y con cuerpo
                env = _envolvente(i, n, 0.006, 1.25)
                f = 115.0 * math.exp(-t * 10.0) + 48.0
                fase += 2.0 * math.pi * f / SAMPLE_RATE
                s = math.sin(fase) * 0.9 + 0.1 * math.sin(2.0 * fase)
            elif k_idx == 2:  # Trap 808: sub-grave largo
                env = _envolvente(i, n, 0.005, 0.95)
                f = 105.0 * math.exp(-t * 8.5) + 38.0
                fase += 2.0 * math.pi * f / SAMPLE_RATE
                s = math.tanh(math.sin(fase) * (1.1 + 0.5 * pot))
            else:  # Punch: ataque rápido
                env = _envolvente(i, n, 0.003, 1.8)
                f = 175.0 * math.exp(-t * 17.0) + 52.0
                fase += 2.0 * math.pi * f / SAMPLE_RATE
                s = math.sin(fase)

        elif categoria == "snare":
            ruido = random.uniform(-1.0, 1.0)
            hp = 0.82 * (hp_prev_y + ruido - hp_prev_x)
            hp_prev_x = ruido
            hp_prev_y = hp
            if k_idx == 0:  # Snare Crisp
                env = _envolvente(i, n, 0.004, 2.2)
                cuerpo = math.sin(2.0 * math.pi * freq * t) * math.exp(-t * 18.0)
                s = 0.72 * hp + 0.28 * cuerpo
            elif k_idx == 1:  # Snare Clap
                env = _envolvente(i, n, 0.003, 1.9)
                multirep = 1.0 + 0.35 * math.sin(2.0 * math.pi * 45.0 * t)
                s = hp * multirep
            else:  # Snare Rim
                env = _envolvente(i, n, 0.002, 3.2)
                clic = math.sin(2.0 * math.pi * (freq * 2.6) * t)
                s = 0.45 * hp + 0.55 * clic

        elif categoria == "hat":
            # Filtro pasa-altos real para que suene a platillo/hi-hat de verdad
            ruido = random.uniform(-1.0, 1.0)
            alpha = 0.88 if k_idx != 1 else 0.91
            hp_y = alpha * (hp_prev_y + ruido - hp_prev_x)
            hp_prev_x = ruido
            hp_prev_y = hp_y

            metal = (
                math.sin(2.0 * math.pi * 7600.0 * t)
                + math.sin(2.0 * math.pi * 10400.0 * t)
                + math.sin(2.0 * math.pi * 13200.0 * t)
            ) / 3.0

            if k_idx == 0:  # Tight
                env = _envolvente(i, n, 0.0015, 4.5)
                s = 1.45 * hp_y + 0.25 * metal
            elif k_idx == 1:  # Bright
                env = _envolvente(i, n, 0.0015, 3.4)
                s = 1.55 * hp_y + 0.45 * metal
            else:  # Open
                env = _envolvente(i, n, 0.002, 1.8)
                s = 1.25 * hp_y + 0.35 * metal

        elif categoria == "crash":
            ruido = random.uniform(-1.0, 1.0)
            alpha = 0.84
            hp_y = alpha * (hp_prev_y + ruido - hp_prev_x)
            hp_prev_x = ruido
            hp_prev_y = hp_y
            shimmer = (
                math.sin(2.0 * math.pi * 5600.0 * t + math.sin(2.0 * math.pi * 16.0 * t))
                + math.sin(2.0 * math.pi * 8800.0 * t)
                + math.sin(2.0 * math.pi * 11900.0 * t)
            ) / 3.0
            dec = 1.45 if k_idx == 0 else 2.3
            env = _envolvente(i, n, 0.006, dec)
            s = 1.15 * hp_y + 0.45 * shimmer

        elif categoria == "lead":
            env = _envolvente(i, n, 0.01, 1.3)
            period = (t * freq) % 1.0
            saw = 2.0 * period - 1.0
            sub = math.sin(2.0 * math.pi * freq * t)
            if k_idx == 0:
                s = 0.62 * saw + 0.38 * sub
            else:
                s = 0.45 * saw + 0.35 * sub + 0.2 * math.sin(2.0 * math.pi * freq * 2.0 * t)

        else:  # synth
            if k_idx == 1:  # Melancholic: ataque suave y armónico más profundo
                env = _envolvente(i, n, 0.025, 1.15)
                s = 0.78 * math.sin(2.0 * math.pi * freq * t) + 0.22 * math.sin(2.0 * math.pi * freq * 1.5 * t)
            elif k_idx == 2:  # Pluck: ataque rápido y caída más marcada
                env = _envolvente(i, n, 0.005, 2.5)
                s = 0.65 * math.sin(2.0 * math.pi * freq * t) + 0.35 * math.sin(2.0 * math.pi * freq * 2.0 * t)
            else:  # Warm
                env = _envolvente(i, n, 0.015, 1.45)
                s = 0.72 * math.sin(2.0 * math.pi * freq * t) + 0.28 * math.sin(2.0 * math.pi * freq * 2.0 * t)

        if pot > 1.25:
            s = math.tanh(s * (1.0 + (pot - 1.25) * 0.85))

        val = int(max(-1.0, min(1.0, s * env * vol * pot)) * 32767)
        muestras.append(val)

    return nombre, muestras


def muestras_a_pygame_sound(muestras: list[int]) -> pygame.mixer.Sound:
    buf = array.array("h", muestras)
    return pygame.mixer.Sound(buffer=buf.tobytes())


def grabar_voz_corta(duracion_seg: float = 2.0) -> tuple[bool, str, list[int]]:
    """
    Intenta grabar audio desde el micrófono (ej. silbido o voz).
    Usa sounddevice si está disponible; si no, avisa de forma segura sin romper la app.
    """
    try:
        import sounddevice as sd  # type: ignore

        num_frames = int(SAMPLE_RATE * duracion_seg)
        grabacion = sd.rec(num_frames, samplerate=SAMPLE_RATE, channels=1, dtype="int16")
        sd.wait()
        muestras = [int(x[0]) for x in grabacion]
        return True, f"Voz/sonido grabado ({duracion_seg:.1f}s)", muestras
    except Exception:
        return (
            False,
            "Para grabar voz/silbido instala 'sounddevice' (pip install sounddevice) y verifica tu micrófono",
            [],
        )


def exportar_mezcla_wav_y_mp3(
    exports_dir: str,
    pads: list[dict],
    secuencia: list[list[bool]],
    n_pasos: int,
    bpm: int,
    subdiv_por_tiempo: int,
    exportar_mp3: bool = True,
) -> tuple[bool, str, str]:
    """
    Mezcla el loop actual y guarda WAV (y MP3 si hay ffmpeg disponible).
    Devuelve (ok, mensaje, ruta_carpeta).
    """
    os.makedirs(exports_dir, exist_ok=True)
    dur_paso = 60.0 / max(40, bpm) / max(1, subdiv_por_tiempo)
    muestras_por_paso = max(1, int(SAMPLE_RATE * dur_paso))
    total_muestras = muestras_por_paso * max(1, n_pasos)

    mezcla = [0.0] * total_muestras
    for step in range(n_pasos):
        inicio = step * muestras_por_paso
        for p_idx, pad in enumerate(pads):
            if p_idx < len(secuencia) and step < len(secuencia[p_idx]) and secuencia[p_idx][step]:
                m_pad = pad["muestras"]
                for k in range(len(m_pad)):
                    pos = inicio + k
                    if pos < total_muestras:
                        mezcla[pos] += m_pad[k] / 32767.0
                    else:
                        break

    pico = max((abs(x) for x in mezcla), default=0.0)
    factor = (0.92 / pico) if pico > 0.92 else 1.0

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_wav = f"neon_track_{stamp}.wav"
    ruta_wav = os.path.join(exports_dir, nombre_wav)

    buf = array.array("h")
    for x in mezcla:
        val = int(max(-1.0, min(1.0, x * factor)) * 32767)
        buf.append(val)

    with wave.open(ruta_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(buf.tobytes())

    if exportar_mp3 and shutil.which("ffmpeg"):
        nombre_mp3 = f"neon_track_{stamp}.mp3"
        ruta_mp3 = os.path.join(exports_dir, nombre_mp3)
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", ruta_wav, "-codec:a", "libmp3lame", "-q:a", "2", ruta_mp3],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return True, f"Exportado WAV + MP3 en exports/ ({nombre_mp3})", exports_dir
        except Exception:
            return True, f"Exportado {nombre_wav} (error al convertir MP3)", exports_dir

    if exportar_mp3:
        return True, f"Exportado {nombre_wav} (instala ffmpeg para generar también .mp3)", exports_dir

    return True, f"Exportado {nombre_wav}", exports_dir


def abrir_carpeta_en_sistema(carpeta: str):
    os.makedirs(carpeta, exist_ok=True)
    try:
        if os.name == "nt":
            os.startfile(carpeta)  # type: ignore[attr-defined]
    except Exception:
        pass