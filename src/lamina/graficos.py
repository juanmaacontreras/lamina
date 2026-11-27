"""Plots: pole-zero maps (s and z planes), frequency response with templates, and y = f(x)."""

from __future__ import annotations

import argparse
import re

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .estilo import Tema, matplotlib_rc  # noqa: E402
from .lienzo import Pieza, figura_svg  # noqa: E402

ANCHO_FIG = 5.6  # inches; the card adds its margin around


# ---------- parsing ----------

def _num(s: str) -> complex:
    s = s.strip().replace("i", "j").replace(",", ".").replace(" ", "")
    s = re.sub(r"(^|[+\-])j", r"\g<1>1j", s)       # bare j -> 1j
    s = re.sub(r"(\d)\*?j", r"\1j", s)
    return complex(s)


def puntos(texto: str | None) -> list[tuple[complex, int]]:
    """'0, ±j, -1±2j, ±3, 0^2' -> [(value, multiplicity)]. Separator: ';' or whitespace or ','
    between items (decimals use '.')."""
    if not texto:
        return []
    salida: list[tuple[complex, int]] = []
    for item in re.split(r"[;\s]+|,(?=\s)|,(?=[^\d])", texto.strip()):
        if not item:
            continue
        mult = 1
        if "^" in item:
            item, m = item.split("^")
            mult = int(m)
        if "±" in item or "+-" in item:
            item = item.replace("+-", "±")
            a, b = item.split("±")
            base = _num(a) if a else 0
            d = _num(b)
            salida += [(base + d, mult), (base - d, mult)]
        else:
            salida.append((_num(item), mult))
    return salida


def coeficientes(texto: str) -> np.ndarray:
    return np.array([float(c.replace(",", ".")) for c in re.split(r"[\s;]+", texto.strip()) if c])


def _fig(tema: Tema, alto: float = 4.0):
    plt.rcParams.update(matplotlib_rc(tema))
    return plt.figure(figsize=(ANCHO_FIG, alto))


def _etiqueta_valor(z: complex) -> str:
    def f(x: float) -> str:
        r = round(x, 3)
        return f"{r:g}".replace("-", "−").replace(".", ",")
    if abs(z.imag) < 1e-12:
        return f(z.real)
    if abs(z.real) < 1e-12:
        return f"{f(z.imag)}j" if abs(z.imag) != 1 else ("j" if z.imag > 0 else "−j")
    return f"{f(z.real)}{'+' if z.imag > 0 else '−'}{f(abs(z.imag))}j"


# ---------- pole-zero map ----------

def polos(args: argparse.Namespace, tema: Tema) -> Pieza:
    ceros = puntos(args.ceros)
    pols = puntos(args.polos)
    plano_z = args.plano == "z"
    fig = _fig(tema, 4.2)
    ax = fig.add_subplot(111)
    ax.set_aspect("equal")
    todos = [p for p, _ in ceros + pols] or [0j]
    lim = max(1.3 if plano_z else 1.0, max(max(abs(p.real), abs(p.imag)) for p in todos) * 1.3)
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.axhline(0, color=tema.tenue, lw=1)
    ax.axvline(0, color=tema.tenue, lw=1.6 if not plano_z else 1)
    if plano_z:
        t = np.linspace(0, 2 * np.pi, 400)
        ax.plot(np.cos(t), np.sin(t), color=tema.suave, lw=1.3, ls="--")
    elif args.estable:
        ax.axvspan(-lim, 0, color=tema.bien, alpha=0.08, lw=0)
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.grid(True)
    ax.set_xlabel(r"$\mathrm{Re}$" + (r"$\{z\}$" if plano_z else r"$\{s\}=\sigma$"))
    ax.set_ylabel(r"$\mathrm{Im}$" + (r"$\{z\}$" if plano_z else r"$\{s\}=\omega$"))
    for p, m in pols:
        ax.plot(p.real, p.imag, marker="x", ms=13, mew=2.8, color=tema.acento, ls="none")
        if m > 1:
            ax.annotate(f"({m})", (p.real, p.imag), xytext=(9, 7), textcoords="offset points",
                        color=tema.acento, fontsize=11)
    for c, m in ceros:
        ax.plot(c.real, c.imag, marker="o", ms=12, mew=2.6, mfc="none", color=tema.vivo, ls="none")
        if m > 1:
            ax.annotate(f"({m})", (c.real, c.imag), xytext=(9, 7), textcoords="offset points",
                        color=tema.vivo, fontsize=11)
    if args.valores:
        vistos: set[tuple[float, float]] = set()
        for p, _ in ceros + pols:
            k = (round(p.real, 6), round(p.imag, 6))
            if k in vistos:
                continue
            vistos.add(k)
            ax.annotate(_etiqueta_valor(p), (p.real, p.imag), xytext=(10, -15),
                        textcoords="offset points", color=tema.suave, fontsize=11)
    # legend by shape, not only by color
    ax.plot([], [], marker="x", ms=9, mew=2.4, color=tema.acento, ls="none", label="polo")
    ax.plot([], [], marker="o", ms=8, mew=2.2, mfc="none", color=tema.vivo, ls="none", label="cero")
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=11, labelcolor=tema.suave)
    if args.ceros_inf:
        ax.text(1.02, 0.05, f"cero en ∞: {args.ceros_inf}", transform=ax.transAxes,
                color=tema.vivo, fontsize=11)
    return figura_svg(fig)


# ---------- frequency response ----------

def _respuesta(args: argparse.Namespace) -> tuple[np.ndarray, np.ndarray, str]:
    b = coeficientes(args.num)
    a = coeficientes(args.den)
    if args.z:  # H(z) = sum b_k z^-k / sum a_k z^-k, axis Omega in [0, pi]
        w = np.linspace(0, np.pi, 2000)
        zinv = np.exp(-1j * w)
        h = np.polyval(b[::-1], zinv) / np.polyval(a[::-1], zinv)
        return w, h, r"$\Omega$"
    lo, hi = (float(x) for x in args.w.split(":")) if args.w else (None, None)
    if lo is None:
        raices = np.abs(np.concatenate([np.roots(a), np.roots(b) if len(b) > 1 else []]))
        raices = raices[raices > 1e-9]
        c = np.exp(np.mean(np.log(raices))) if raices.size else 1.0
        lo, hi = c / 100, c * 100
    w = np.logspace(np.log10(lo), np.log10(hi), 2000)
    h = np.polyval(b, 1j * w) / np.polyval(a, 1j * w)
    return w, h, r"$\omega$"


def bode(args: argparse.Namespace, tema: Tema) -> Pieza:
    w, h, xl = _respuesta(args)
    mod = np.abs(h)
    db = 20 * np.log10(np.maximum(mod, 1e-12))
    filas = 2 if args.fase else 1
    fig = _fig(tema, 3.3 * filas)
    ax = fig.add_subplot(filas, 1, 1)
    y = mod if args.lineal else (-db if args.atenuacion else db)
    ax.plot(w, y, color=tema.acento)
    rectas = (args.asintotas or args.pendientes) and not args.z and not args.lineal
    if rectas:
        b, a = coeficientes(args.num), coeficientes(args.den)
        signo = -1 if args.atenuacion else 1
        ax.plot(w, signo * asintotas_de(b, a, w), color=tema.tenue, lw=1.3, ls="--")
    if not args.z:
        ax.set_xscale("log")
    if args.z:
        ax.set_xlim(0, np.pi)
        ax.set_xticks([0, np.pi / 4, np.pi / 2, 3 * np.pi / 4, np.pi],
                      ["0", r"$\pi/4$", r"$\pi/2$", r"$3\pi/4$", r"$\pi$"])
    ax.set_ylabel(r"$|H|$" if args.lineal else (r"$A$ [dB]" if args.atenuacion else r"$|H|$ [dB]"))
    if not args.lineal:
        piso = np.percentile(y, 2 if not args.atenuacion else 98)
        if args.atenuacion:
            ax.set_ylim(min(-1, y.min() - 3), max(piso, 10))
        else:
            ax.set_ylim(max(piso, y.max() - 80), y.max() + 5)
    if getattr(args, "y", None):
        ax.set_ylim(*(float(v) for v in args.y.split(":")))
    if rectas and args.pendientes:
        raices = [abs(r) for c in (b, a) if len(np.trim_zeros(c, "f")) > 1
                  for r in np.roots(np.trim_zeros(c, "f")) if abs(r) > 1e-9]
        quiebres = np.unique(np.round([w[0], *[q for q in raices if w[0] < q < w[-1]], w[-1]], 9))
        _rotulos_pendiente(ax, quiebres, signo * asintotas_de(b, a, quiebres), tema)
    ax.grid(True, which="both")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if args.marcar is not None:
        nivel = args.marcar
        ax.axhline(nivel, color=tema.aviso, lw=1.2, ls="--")
        cruces = np.where(np.diff(np.sign(y - nivel)))[0]
        for i in cruces[:3]:
            x0 = w[i] + (w[i + 1] - w[i]) * (nivel - y[i]) / (y[i + 1] - y[i])
            ax.axvline(x0, color=tema.aviso, lw=1, ls=":")
            ax.annotate(f"{x0:.3g}".replace(".", ","), (x0, nivel), xytext=(5, 6), textcoords="offset points",
                        color=tema.aviso, fontsize=11)
    if args.plantilla:
        _plantilla(ax, args.plantilla, tema, atenuacion=args.atenuacion)
    cotas(ax, args.cota, tema)
    if args.fase:
        ax2 = fig.add_subplot(2, 1, 2, sharex=ax)
        ax2.plot(w, np.degrees(np.unwrap(np.angle(h))), color=tema.vivo)
        ax2.set_ylabel(r"fase [°]")
        ax2.grid(True, which="both")
        for s in ("top", "right"):
            ax2.spines[s].set_visible(False)
        ax2.set_xlabel(xl)
    else:
        ax.set_xlabel(xl)
    fig.tight_layout()
    return figura_svg(fig)


def _plantilla(ax, texto: str, tema: Tema, atenuacion: bool) -> None:
    """'wp=1 Ap=3 ws=2 As=40' (low-pass; add tipo=pa for high-pass): shades the forbidden zones."""
    p = {k.strip(): float(v.replace(",", ".")) for k, v in
         (x.split("=") for x in re.split(r"[\s;]+", texto.strip()) if "=" in x and not x.startswith("tipo"))}
    pasa_altos = "tipo=pa" in texto
    wp, ws, ap, as_ = p["wp"], p["ws"], p.get("Ap", 3), p.get("As", 40)
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    kw = dict(color=tema.mal, alpha=0.18, lw=0)
    banda_paso = (x0, wp) if not pasa_altos else (wp, x1)
    banda_rech = (ws, x1) if not pasa_altos else (x0, ws)
    if atenuacion:
        ax.fill_between(banda_paso, ap, y1, **kw)
        ax.fill_between(banda_rech, y0, as_, **kw)
    else:
        ax.fill_between(banda_paso, y0, -ap, **kw)
        ax.fill_between(banda_rech, -as_, y1, **kw)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)


# ---------- y = f(x) ----------

_SEGURO = {k: getattr(np, k) for k in ("sin", "cos", "tan", "exp", "log", "log10", "sqrt", "abs",
                                          "arctan", "arcsin", "arccos", "sinh", "cosh", "tanh",
                                          "arccosh", "arcsinh", "pi", "e", "where", "sign")}
_SEGURO.update(ln=np.log, atan=np.arctan, acosh=np.arccosh, cosh=np.cosh)


def _evaluar(expr: str, x: np.ndarray) -> np.ndarray:
    expr = expr.replace("^", "**")
    with np.errstate(all="ignore"):
        y = eval(expr, {"__builtins__": {}}, {**_SEGURO, "x": x})  # noqa: S307 - local tool, own input
    return np.broadcast_to(np.asarray(y, dtype=float), x.shape)


def curva(args: argparse.Namespace, tema: Tema) -> Pieza:
    lo, hi = (float(v) for v in args.x.split(":"))
    x = np.linspace(lo, hi, 1500)
    fig = _fig(tema, 3.6)
    ax = fig.add_subplot(111)
    colores = [tema.acento, tema.vivo, tema.aviso, tema.bien]
    estilos = ["-", "--", "-.", ":"]
    for i, e in enumerate(args.expr):
        nombre, _, cuerpo = e.partition("=") if "=" in e else ("", "", e)
        y = _evaluar(cuerpo or nombre, x)
        ax.plot(x, y, color=colores[i % 4], ls=estilos[i % 4],
                label=f"${nombre.strip()}$" if cuerpo and len(args.expr) > 1 else None)
    if args.y:
        ax.set_ylim(*(float(v) for v in args.y.split(":")))
    if args.logx:
        ax.set_xscale("log")
    ax.axhline(0, color=tema.tenue, lw=0.8)
    ax.grid(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_xlabel(f"${args.xlabel}$")
    if len(args.expr) > 1:
        ax.legend(labelcolor=tema.suave)
    cotas(ax, args.cota, tema)
    fig.tight_layout()
    return figura_svg(fig)


# ---------- annotations shared by every plot ----------

def _cota(texto: str) -> tuple[float, float, str, tuple[float, float] | None]:
    """'0.1,-40:−40' -> (0.1, -40, '−40', None); '1,0:−6@40,-30' sets the text offset in points."""
    donde, _, resto = texto.partition(":")
    etiqueta, _, ofs = resto.partition("@")
    x, y = (float(v.replace(" ", "")) for v in donde.split(","))
    off = tuple(float(v) for v in ofs.split(",")) if ofs else None
    return x, y, etiqueta.replace("-", "−") if re.fullmatch(r"-?[\d.,]+", etiqueta) else etiqueta, off


def cotas(ax, lista: list[str] | None, tema: Tema) -> None:
    """Arrows pointing at (x, y) with a label, like the marks a printed exam puts on a plot.
    The label goes up-left of the point unless an offset is given."""
    for c in lista or []:
        x, y, et, off = _cota(c)
        ax.annotate(et, (x, y), xytext=off or (-55, 22), textcoords="offset points", fontsize=15,
                    color=tema.tinta, ha="center", va="center",
                    arrowprops=dict(arrowstyle="-|>", color=tema.tinta, lw=1.3, shrinkA=4, shrinkB=1,
                                    mutation_scale=13))


def _pendiente(dy_dec: float) -> str:
    n = round(dy_dec)
    return ("+" if n > 0 else "−" if n < 0 else "") + f"{abs(n)} dB/déc"


def _rotulos_pendiente(ax, xs: np.ndarray, ys: np.ndarray, tema: Tema) -> None:
    """Writes each segment's slope at its middle, on the outer side of the line."""
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        dec = np.log10(x1) - np.log10(x0)
        if dec <= 0:
            continue
        xm, ym = 10 ** ((np.log10(x0) + np.log10(x1)) / 2), (y0 + y1) / 2
        # offset along the segment's normal (in screen space), on its upper side
        (ax0, ay0), (ax1, ay1) = ax.transData.transform([(x0, y0), (x1, y1)])
        nx, ny = -(ay1 - ay0), ax1 - ax0
        if ny < 0:
            nx, ny = -nx, -ny
        largo = np.hypot(nx, ny) or 1
        off = (30 * nx / largo, 20 * ny / largo)
        ax.annotate(_pendiente((y1 - y0) / dec), (xm, ym), xytext=off, textcoords="offset points",
                    ha="center", va="center", fontsize=12, color=tema.vivo,
                    bbox=dict(boxstyle="round,pad=0.25", fc=tema.fondo, ec=tema.vivo, lw=0.8))


# ---------- magnitude drawn from its break points (as an exam prints it) ----------

def leer_quiebres(texto: str) -> tuple[np.ndarray, np.ndarray]:
    """'0.01:-80 1:0 100:-40' -> (x, dB). x must grow."""
    pares = [p.split(":") for p in re.split(r"[\s;]+", texto.strip()) if p]
    xs = np.array([float(a.replace(",", ".")) for a, _ in pares])
    ys = np.array([float(b.replace(",", ".")) for _, b in pares])
    if len(xs) < 2 or np.any(np.diff(xs) <= 0) or np.any(xs <= 0):
        raise ValueError("--puntos: al menos dos, con ω > 0 y creciente: '0.01:-80 1:0 100:-40'")
    return xs, ys


def asintotas(args: argparse.Namespace, tema: Tema) -> Pieza:
    """A magnitude plot from its break points, without H(s): to draw an exam's statement, or to
    teach reading slopes. --suave rounds the corners like a real response."""
    xs, ys = leer_quiebres(args.puntos)
    lx = np.log10(xs)
    t = np.linspace(lx[0], lx[-1], 1500)
    y = np.interp(t, lx, ys)
    if args.suave:  # gaussian blur in log ω; the ends continue their own slope
        paso = t[1] - t[0]
        m = int(3 * args.suave / paso)
        k = np.arange(-m, m + 1)
        g = np.exp(-0.5 * (k * paso / args.suave) ** 2)
        g /= g.sum()
        izq = t[0] - paso * np.arange(m, 0, -1)
        der = t[-1] + paso * np.arange(1, m + 1)
        p0 = (ys[1] - ys[0]) / (lx[1] - lx[0])
        p1 = (ys[-1] - ys[-2]) / (lx[-1] - lx[-2])
        y = np.convolve(np.concatenate([ys[0] + p0 * (izq - lx[0]), y, ys[-1] + p1 * (der - lx[-1])]),
                        g, mode="valid")
        # like a real response, a rounded peak sits a few dB under its corner
    fig = _fig(tema, 3.6)
    ax = fig.add_subplot(111)
    ax.plot(10 ** t, y, color=tema.acento)
    if args.rectas:
        ax.plot(xs, ys, color=tema.tenue, lw=1.2, ls="--")
    ax.set_xscale("log")
    ax.set_xlim(xs[0], xs[-1])
    lo, hi = (float(v) for v in args.y.split(":")) if args.y else (ys.min() - 5, ys.max() + 5)
    ax.set_ylim(lo, hi)
    ax.grid(True, which="both")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_xlabel(args.xlabel or r"$\omega$ [rad/s]")
    ax.set_ylabel(args.ylabel or r"$|T|$ [dB]")
    if args.pendientes:
        _rotulos_pendiente(ax, xs, ys, tema)
    cotas(ax, args.cota, tema)
    fig.tight_layout()
    return figura_svg(fig)


def asintotas_de(b: np.ndarray, a: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Straight-line Bode of b(s)/a(s): each root r acts as |r| below ω = |r| and as ω above it
    (a root at 0 is ω everywhere); complex pairs count twice at their modulus."""
    def lado(c: np.ndarray) -> np.ndarray:
        c = np.trim_zeros(c, "f")
        k = abs(c[0])
        out = np.full_like(w, k, dtype=float)
        for r in (np.roots(c) if len(c) > 1 else []):
            m = abs(r)
            out *= w if m < 1e-9 else np.where(w < m, m, w)
        return out
    return 20 * np.log10(lado(b) / lado(a))


# ---------- impulse response h[n] ----------

def impulso(b: np.ndarray, a: np.ndarray, n: int) -> np.ndarray:
    """h[n] of b(z⁻¹)/a(z⁻¹) by running the difference equation."""
    b, a = b / a[0], a / a[0]
    x = np.zeros(n)
    x[0] = 1
    y = np.zeros(n)
    for i in range(n):
        acc = sum(b[k] * x[i - k] for k in range(len(b)) if i - k >= 0)
        acc -= sum(a[k] * y[i - k] for k in range(1, len(a)) if i - k >= 0)
        y[i] = acc
    return y


def muestras(args: argparse.Namespace, tema: Tema) -> Pieza:
    """Stem plot of a sequence: given directly (--h) or as the impulse response of b/a."""
    if args.h:
        h = coeficientes(args.h)
    else:
        if not args.b:
            raise ValueError("muestras: --h '1 2 1' o --b (y --a) del filtro")
        b = coeficientes(args.b)
        a = coeficientes(args.a) if args.a else np.array([1.0])
        h = impulso(b, a, args.n or (len(b) + (12 if args.a else 2)))
    n0 = args.desde or 0
    n = np.arange(n0, n0 + len(h))
    fig = _fig(tema, 3.0)
    ax = fig.add_subplot(111)
    ml, sl, bl = ax.stem(n, h, basefmt=" ")
    plt.setp(sl, color=tema.acento, lw=1.8)
    plt.setp(ml, color=tema.acento, ms=7, mfc=tema.fondo, mew=2)
    ax.axhline(0, color=tema.tenue, lw=1)
    if args.centro is not None:
        ax.axvline(args.centro, color=tema.aviso, lw=1.2, ls="--")
    if args.valores:
        for xi, yi in zip(n, h):
            if abs(yi) > 1e-12:
                ax.annotate(f"{yi:.3g}".replace(".", ",").replace("-", "−"), (xi, yi),
                            xytext=(0, 8 if yi >= 0 else -16), textcoords="offset points",
                            ha="center", fontsize=11, color=tema.suave)
    ax.set_xticks(n if len(n) <= 24 else n[:: max(1, len(n) // 12)])
    m = max(abs(h).max(), 1e-9)
    ax.set_ylim(min(h.min(), 0) - 0.2 * m, max(h.max(), 0) + 0.25 * m)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(True, axis="y")
    ax.set_xlabel(r"$n$")
    ax.set_ylabel(f"${args.nombre}[n]$")
    fig.tight_layout()
    return figura_svg(fig)
