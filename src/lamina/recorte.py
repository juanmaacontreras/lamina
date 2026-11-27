"""Cutting a statement out of a scanned exam (PDF or photo), cleaned for the chat.

Raster on purpose: it is a copy of the source, not a drawing. `--grilla` prints the page with a
labelled 10 % grid so the crop box can be chosen in one look; `--caja` cuts it, trims the white
border and (with --limpiar) whitens the paper of a photo.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from .estilo import TEXTO
from .lienzo import carpeta_cache, clave


def _pagina(ruta: Path, pagina: int, dpi: int) -> Image.Image:
    if ruta.suffix.lower() == ".pdf":
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(str(ruta))
        if not 1 <= pagina <= len(doc):
            raise ValueError(f"el PDF tiene {len(doc)} páginas")
        return doc[pagina - 1].render(scale=dpi / 72).to_pil().convert("RGB")
    return ImageOps.exif_transpose(Image.open(ruta)).convert("RGB")


def _grilla(im: Image.Image) -> Image.Image:
    im = im.copy()
    dib = ImageDraw.Draw(im)
    w, h = im.size
    fuente = ImageFont.truetype(TEXTO, max(14, w // 60))
    for i in range(1, 20):
        f = i / 20
        fuerte = i % 2 == 0
        color = (191, 97, 106) if fuerte else (235, 203, 139)
        dib.line([(f * w, 0), (f * w, h)], fill=color, width=2 if fuerte else 1)
        dib.line([(0, f * h), (w, f * h)], fill=color, width=2 if fuerte else 1)
        if fuerte:
            t = f"{f:.1f}".replace(".", ",")
            dib.text((f * w + 3, 3), t, fill=(191, 97, 106), font=fuente)
            dib.text((3, f * h + 2), t, fill=(191, 97, 106), font=fuente)
    return im


def _recortar_blanco(im: Image.Image, margen: int) -> Image.Image:
    gris = np.asarray(im.convert("L"))
    tinta = np.where(gris < 200)
    if not tinta[0].size:
        return im
    y0, y1, x0, x1 = tinta[0].min(), tinta[0].max(), tinta[1].min(), tinta[1].max()
    w, h = im.size
    return im.crop((max(0, x0 - margen), max(0, y0 - margen), min(w, x1 + margen), min(h, y1 + margen)))


def _limpiar(im: Image.Image) -> Image.Image:
    """Photo of paper -> white paper: divides by a blurred background, then stretches."""
    from PIL import ImageFilter
    gris = im.convert("L")
    fondo = gris.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(max(im.size) / 60))
    a = np.asarray(gris, dtype=float) / np.maximum(np.asarray(fondo, dtype=float), 1)
    a = np.clip((a - 0.25) / 0.68, 0, 1) * 255
    return Image.fromarray(a.astype(np.uint8)).convert("RGB")


def recorte(args: argparse.Namespace) -> Path:
    ruta = Path(args.archivo)
    im = _pagina(ruta, args.pagina, args.dpi)
    if args.grilla:
        im = _grilla(im)
    else:
        if args.caja:
            x0, y0, x1, y1 = (float(v) for v in args.caja.split(","))
            w, h = im.size
            im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
        if args.limpiar:
            im = _limpiar(im)
        if not args.sin_recortar:
            im = _recortar_blanco(im, margen=args.dpi // 8)
        for c in args.tapar or []:  # white boxes over marks the student must not see (grades, notes)
            x0, y0, x1, y1 = (float(v) for v in c.split(","))
            w, h = im.size
            ImageDraw.Draw(im).rectangle((x0 * w, y0 * h, x1 * w, y1 * h), fill="white")
    salida = Path(args.salida) if args.salida else carpeta_cache() / (
        "recorte-" + clave(str(ruta.resolve()), ruta.stat().st_mtime_ns, vars(args)) + ".png")
    salida.parent.mkdir(parents=True, exist_ok=True)
    im.save(salida.with_suffix(".png"), optimize=True)
    return salida.with_suffix(".png")
