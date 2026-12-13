# Neon Synth Pads

Estudio interactivo de síntesis de audio y ritmos en Python y Pygame con interfaz responsiva, efectos visuales reactivos, secuenciador por tiempos, detección de estilo/mood en vivo, presets en JSON y exportación local a WAV/MP3.

## Características

- **Síntesis por pads:** múltiples variantes para *kick*, *snare*, *hi-hat*, *crash*, *synth* y *lead*, con control de volumen y potencia/FX.
- **Secuenciador dinámico:** compases configurables (`2/4`, `4/4`, `8/4`) con marcadores de tiempo (`T1`, `T2`...) y reproducción en bucle.
- **Análisis en vivo:** estimación en tiempo real de estilo/género musical y estado de ánimo (*mood*).
- **Grabación y exportación:** captura opcional de voz o silbido por micrófono (`sounddevice`), guardado de presets en `presets.json` y exportación de audio a WAV/MP3 (con `ffmpeg`).
- **Ayuda integrada:** guía de uso accesible directamente desde la aplicación con `F1`.

## Estructura del proyecto

```text
neon-synth-pads/
├── synth.py           # Interfaz Pygame, animaciones, secuenciador, presets y guía (F1)
├── audio_engine.py    # Generación de sonidos, grabación de audio y exportación WAV/MP3
├── music_analyzer.py  # Análisis en tiempo real de estilo/género y mood
└── presets.json       # Presets guardados de configuración
