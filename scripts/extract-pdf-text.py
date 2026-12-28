#!/usr/bin/env python3
"""Extrae texto de PDFs a Markdown para que los tutores puedan leerlos/citarlos.

Uso:
  python3 scripts/extract-pdf-text.py ruta/al/archivo.pdf [otros.pdf ...]
  python3 scripts/extract-pdf-text.py --force ruta/al/archivo.pdf
  python3 scripts/extract-pdf-text.py --out salida.md ruta/al/archivo.pdf

Genera por defecto: <pdf>.md (misma carpeta) con marcadores "## Página N".
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path


def load_reader():
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception:
        print(
            "Error: falta la dependencia 'pypdf'.\n"
            "Instala con: python3 -m pip install --user pypdf",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return PdfReader


def extract_pdf(pdf_path: Path, out_path: Path, force: bool) -> tuple[bool, str]:
    if out_path.exists() and not force:
        return False, f"omitido (ya existe): {out_path}"

    PdfReader = load_reader()
    try:
        reader = PdfReader(str(pdf_path))
    except Exception as e:
        return False, f"ERROR leyendo PDF: {pdf_path}: {e}"

    if getattr(reader, "is_encrypted", False):
        try:
            reader.decrypt("")
        except Exception as e:
            return False, f"ERROR PDF cifrado: {pdf_path}: {e}"

    pages = list(getattr(reader, "pages", []))
    parts: list[str] = []
    empty_pages = 0
    for i, page in enumerate(pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as e:
            text = f"[Error extrayendo página {i}: {e}]"
        # Normaliza saltos de línea y espacios finales.
        text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
        if not text:
            empty_pages += 1
            text = "[Sin texto extraíble en esta página]"
        parts.append(f"## Página {i}\n\n{text}")

    body = "\n\n".join(parts).strip()
    if not body or all("[Sin texto extraíble en esta página]" in p for p in parts):
        return False, (
            f"ERROR extracción vacía (posible PDF escaneado/imagen): {pdf_path}. "
            "Se necesita OCR o el texto proporcionado por el usuario."
        )

    now = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    header = (
        f"# Texto extraído: {pdf_path.name}\n\n"
        f"- Fuente: `{pdf_path.as_posix()}`\n"
        f"- Páginas: {len(pages)}\n"
        f"- Fecha de extracción: {now}\n"
        f"- Nota: extracción automática (pypdf). Puede contener errores de formato. "
        f"Cita siempre el PDF original y la página/sección.\n"
        f"- Aviso: usar solo como apoyo de estudio; no reproducir ni afirmar posesión "
        f"del texto completo de obras protegidas más allá del archivo local.\n"
    )
    if empty_pages:
        header += f"- Páginas sin texto extraíble: {empty_pages}/{len(pages)}\n"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(header + "\n" + body + "\n", encoding="utf-8")
    return True, f"OK: {out_path} ({len(pages)} páginas, {empty_pages} vacías)"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Extrae texto de PDFs a Markdown.")
    parser.add_argument("pdfs", nargs="+", help="Ruta(s) al PDF a extraer")
    parser.add_argument("--force", action="store_true", help="Sobrescribe la salida si ya existe")
    parser.add_argument(
        "--out",
        help="Ruta de salida (solo válido cuando se pasa un único PDF). Por defecto: <pdf>.md",
    )
    args = parser.parse_args(argv)

    pdf_paths = [Path(p) for p in args.pdfs]
    if args.out and len(pdf_paths) != 1:
        print("Error: --out solo se puede usar con un único PDF.", file=sys.stderr)
        return 2

    status = 0
    for pdf_path in pdf_paths:
        if not pdf_path.exists():
            print(f"ERROR no existe: {pdf_path}", file=sys.stderr)
            status = 1
            continue
        if pdf_path.suffix.lower() != ".pdf":
            print(f"ERROR no parece PDF: {pdf_path}", file=sys.stderr)
            status = 1
            continue

        out_path = Path(args.out) if args.out else pdf_path.with_suffix(pdf_path.suffix + ".md")
        ok, msg = extract_pdf(pdf_path, out_path, force=args.force)
        print(msg)
        if not ok and msg.startswith("ERROR"):
            status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
