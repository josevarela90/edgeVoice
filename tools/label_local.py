#!/usr/bin/env python3

import csv
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "inventory.csv"
WAV_DIR = BASE_DIR / "holdout_medium_turbo_v2"

GT_COL = "ground_truth_human"
CMD_COL = "command_ground_truth"
NOTES_COL = "human_notes"


def find_player():
    """
    Busca un reproductor disponible.
    Prioridad:
      ffplay -> mpv -> paplay -> aplay
    """
    candidates = [
        ("ffplay", ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]),
        ("mpv", ["mpv", "--no-video", "--really-quiet"]),
        ("paplay", ["paplay"]),
        ("aplay", ["aplay", "-q"]),
    ]

    for program, command in candidates:
        if shutil.which(program):
            return program, command

    return None, None


def detect_filename_column(fieldnames):
    candidates = [
        "filename",
        "file",
        "wav",
        "wav_file",
        "wav_filename",
        "path",
        "filepath",
    ]

    for name in candidates:
        if name in fieldnames:
            return name

    # Fallback: buscar alguna columna cuyo nombre sugiera WAV/archivo.
    for name in fieldnames:
        low = name.lower()
        if "wav" in low or "file" in low:
            return name

    raise RuntimeError(
        "No pude identificar la columna que contiene el nombre del WAV.\n"
        f"Columnas encontradas: {fieldnames}"
    )


def detect_duration_column(fieldnames):
    candidates = [
        "duration_s",
        "duration_sec",
        "duration_seconds",
        "duration",
        "duration_ms",
    ]

    for name in candidates:
        if name in fieldnames:
            return name

    return None


def load_csv():
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)

        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel

        reader = csv.DictReader(f, dialect=dialect)

        if reader.fieldnames is None:
            raise RuntimeError("inventory.csv no tiene encabezados.")

        fieldnames = list(reader.fieldnames)
        rows = list(reader)

    return rows, fieldnames, dialect


def atomic_save(rows, fieldnames, dialect):
    """
    Reescribe inventory.csv de forma atómica.
    """
    fd, tmp_name = tempfile.mkstemp(
        prefix="inventory.",
        suffix=".tmp",
        dir=str(CSV_PATH.parent),
        text=True,
    )

    os.close(fd)
    tmp_path = Path(tmp_name)

    try:
        with tmp_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=fieldnames,
                dialect=dialect,
                extrasaction="ignore",
            )
            writer.writeheader()
            writer.writerows(rows)

            f.flush()
            os.fsync(f.fileno())

        os.replace(tmp_path, CSV_PATH)

    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def play_wav(path, player_command):
    if not path.exists():
        print(f"\nERROR: no existe:\n{path}")
        return False

    try:
        subprocess.run(
            player_command + [str(path)],
            check=False,
        )
        return True

    except KeyboardInterrupt:
        print("\nReproducción interrumpida.")
        return False


def is_complete(row):
    return bool(row.get(GT_COL, "").strip()) and bool(
        row.get(CMD_COL, "").strip()
    )


def prompt_required(label, old_value=""):
    """
    Campo obligatorio.
    """
    while True:
        if old_value:
            print(f"Valor actual: {old_value}")

        value = input(f"{label}: ").strip()

        if value:
            return value

        print("Este campo no debe quedar vacío.")


def prompt_optional(label, old_value=""):
    """
    Campo opcional. Enter deja vacío.
    """
    if old_value:
        print(f"Valor actual: {old_value}")

    return input(f"{label} [opcional]: ").strip()


def main():
    if not CSV_PATH.exists():
        print(f"ERROR: no existe {CSV_PATH}")
        sys.exit(1)

    if not WAV_DIR.exists():
        print(f"ERROR: no existe {WAV_DIR}")
        sys.exit(1)

    rows, fieldnames, dialect = load_csv()

    required_columns = [GT_COL, CMD_COL, NOTES_COL]
    missing = [c for c in required_columns if c not in fieldnames]

    if missing:
        print(f"ERROR: faltan columnas en inventory.csv: {missing}")
        sys.exit(1)

    filename_col = detect_filename_column(fieldnames)
    duration_col = detect_duration_column(fieldnames)

    player_name, player_command = find_player()

    if not player_command:
        print(
            "ERROR: no encontré reproductor.\n"
            "Instala uno, por ejemplo:\n\n"
            "  sudo apt install ffmpeg\n\n"
            "o:\n\n"
            "  sudo apt install alsa-utils"
        )
        sys.exit(1)

    total = len(rows)
    completed = sum(is_complete(row) for row in rows)

    print("=" * 70)
    print("HOLDOUT HUMAN LABELER")
    print("=" * 70)
    print(f"CSV:        {CSV_PATH}")
    print(f"WAV:        {WAV_DIR}")
    print(f"Archivos:   {total}")
    print(f"Completos:  {completed}/{total}")
    print(f"Player:     {player_name}")
    print()
    print("Controles:")
    print("  Enter = reproducir / empezar etiquetado")
    print("  r     = reproducir nuevamente")
    print("  s     = saltar esta muestra")
    print("  q     = guardar y salir")
    print("=" * 70)

    for idx, row in enumerate(rows, start=1):

        # Reanudar desde las muestras incompletas.
        if is_complete(row):
            continue

        filename = row.get(filename_col, "").strip()

        if not filename:
            print(f"\nERROR: fila {idx} no tiene filename.")
            continue

        wav_path = WAV_DIR / filename

        print()
        print("=" * 70)
        print(f"MUESTRA {idx} / {total}")
        print("=" * 70)
        print(f"Archivo:   {filename}")

        if duration_col:
            print(f"Duración:  {row.get(duration_col, '')}")

        print(f"Ruta:      {wav_path}")

        while True:
            print()
            cmd = input(
                "[Enter=reproducir | r=repetir | s=saltar | q=salir] > "
            ).strip().lower()

            if cmd == "q":
                atomic_save(rows, fieldnames, dialect)
                print("\nGuardado. Puedes continuar ejecutando nuevamente el script.")
                return

            if cmd == "s":
                print("Muestra saltada temporalmente.")
                break

            if cmd in ("", "r"):
                play_wav(wav_path, player_command)

                # Después de reproducir permitimos repetir antes de etiquetar.
                action = input(
                    "\n[Enter=etiquetar | r=repetir | s=saltar | q=salir] > "
                ).strip().lower()

                if action == "r":
                    continue

                if action == "s":
                    print("Muestra saltada temporalmente.")
                    break

                if action == "q":
                    atomic_save(rows, fieldnames, dialect)
                    print("\nGuardado.")
                    return

                if action != "":
                    print("Opción desconocida.")
                    continue

                print()
                print("Escribe EXACTAMENTE lo que tú escuchas.")
                print("No uses ninguna salida de Whisper.")
                print()

                gt = prompt_required(
                    "ground_truth_human",
                    row.get(GT_COL, ""),
                )

                command_gt = prompt_required(
                    "command_ground_truth",
                    row.get(CMD_COL, ""),
                )

                notes = prompt_optional(
                    "human_notes",
                    row.get(NOTES_COL, ""),
                )

                print()
                print("-" * 70)
                print(f"ground_truth_human : {gt}")
                print(f"command_ground_truth: {command_gt}")
                print(f"human_notes          : {notes or '(vacío)'}")
                print("-" * 70)

                confirm = input(
                    "¿Guardar? [Enter=sí | r=repetir edición | q=salir] > "
                ).strip().lower()

                if confirm == "q":
                    atomic_save(rows, fieldnames, dialect)
                    print("\nNo se guardó esta muestra. CSV anterior preservado.")
                    return

                if confirm == "r":
                    continue

                if confirm != "":
                    print("Opción desconocida; no se guardó todavía.")
                    continue

                row[GT_COL] = gt
                row[CMD_COL] = command_gt
                row[NOTES_COL] = notes

                atomic_save(rows, fieldnames, dialect)

                completed = sum(is_complete(r) for r in rows)

                print(
                    f"\n✓ Muestra {idx} guardada. "
                    f"Progreso: {completed}/{total}"
                )

                break

    completed = sum(is_complete(row) for row in rows)

    print()
    print("=" * 70)

    if completed == total:
        print(f"ETIQUETADO COMPLETO: {completed}/{total}")
    else:
        print(f"ETIQUETADO PARCIAL: {completed}/{total}")

    print(f"CSV guardado en: {CSV_PATH}")
    print("=" * 70)


if __name__ == "__main__":
    main()
