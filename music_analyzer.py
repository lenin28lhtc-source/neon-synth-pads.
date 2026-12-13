def analizar_estilo_y_mood(
    pads: list[dict],
    secuencia: list[list[bool]],
    n_pasos: int,
    tiempos_compas: int,
    bpm: int,
) -> tuple[str, str]:
    """Analiza el patrón rítmico, BPM y notas activas para clasificar estilo y mood."""
    kick_steps = [s for s in range(n_pasos) if len(secuencia) > 0 and s < len(secuencia[0]) and secuencia[0][s]]
    snare_steps = [s for s in range(n_pasos) if len(secuencia) > 1 and s < len(secuencia[1]) and secuencia[1][s]]
    hat_steps = [s for s in range(n_pasos) if len(secuencia) > 2 and s < len(secuencia[2]) and secuencia[2][s]]

    notas_activas = set()
    for p_idx in range(4, len(pads)):
        if p_idx < len(secuencia):
            if any(secuencia[p_idx][s] for s in range(min(n_pasos, len(secuencia[p_idx])))):
                nota = pads[p_idx].get("nota_id")
                if nota:
                    notas_activas.add(nota)

    # Clasificación de estilo rítmico
    four_on_floor = len(kick_steps) >= tiempos_compas and all((s % 4 == 0) for s in kick_steps[:tiempos_compas])
    dembow_hits = sum(1 for s in snare_steps if (s % 8) in (3, 6))
    trap_hats = len(hat_steps) >= max(6, int(n_pasos * 0.55))

    if four_on_floor and bpm >= 122:
        estilo = "TECHNO"
    elif dembow_hits >= 1 and bpm <= 116:
        estilo = "REGGAETÓN"
    elif trap_hats and not four_on_floor:
        estilo = "TRAP"
    elif len(kick_steps) + len(snare_steps) + len(hat_steps) == 0 and notas_activas:
        estilo = "AMBIENT / SYNTH"
    else:
        estilo = "ELECTRO / FUSIÓN"

    # Clasificación de mood / vibra
    melancolicas = {"A", "E", "D", "B"}
    romanticas = {"C", "E", "G", "A"}
    tiene_mel = len(notas_activas & melancolicas) >= 1
    tiene_rom = len(notas_activas & romanticas) >= 2 and bpm <= 116

    if tiene_mel and ("C" not in notas_activas or bpm < 116):
        mood = "MELANCÓLICO"
    elif tiene_rom:
        mood = "ROMÁNTICO"
    elif bpm >= 128 or len(hat_steps) >= int(n_pasos * 0.6):
        mood = "ENÉRGICO"
    elif not notas_activas and kick_steps:
        mood = "OSCURO / RÍTMICO"
    else:
        mood = "VIBRANTE"

    return estilo, mood