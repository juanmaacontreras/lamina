# Lámina

Drawings for the study chat. One command, one image: formulas with ✔/✘ and correction boxes,
pole-zero maps (s and z planes), frequency response with templates, ladder networks, digital
filter block diagrams, and y = f(x). Each command writes a PNG (to send into the chat) and an
SVG (for the vault), in the ecosystem's Nord look, dark by default.

Pure Python (ziamath, matplotlib, schemdraw, resvg): no TeX and nothing from the PC, so it runs
the same in a cloud session as on the PC. Repeated drawings come from the cache
(`~/.cache/lamina`, or `$LAMINA_CACHE`).

## Install

```bash
uv tool install --editable ~/projects/lamina                              # PC
uv tool install git+https://github.com/juanmaacontreras/lamina            # cloud session
```

## Use

Every command prints two lines: the PNG path, then the SVG path. Common options: `--claro` (light,
for printing), `--titulo`, `-o PATH`, `--pizarron NOTE.md` (append to the session note, SVGs
next to it). Decimals take a dot; labels come out with a comma.

| Type | Example |
|---|---|
| `formula` | `lamina formula 'k_0=\lim_{s\to0}sF' '2k_1=-\tfrac{15}{2}' --bien 1 --mal 2 --error 'Revisá $s^2$…' --pista '…'` |
| `polos` | `lamina polos --polos '0 ±2j' --ceros '±j ±3j' --valores` · `--z` (unit circle) · `--estable` · `0^2` = double |
| `bode` | `lamina bode --num 1 --den '1 2 2 1' --marcar -3 --plantilla 'wp=1 Ap=3 ws=3 As=25' --fase` · `--z` (coefficients in z⁻ᵏ, axis Ω) · `--atenuacion` · `--lineal` · `--w 0.1:10` |
| `curva` | `lamina curva 'T_3=cos(3*arccos(x))' 'T_4=cos(4*arccos(x))' --x -1:1` (numpy names) |
| `escalera` | `lamina escalera 'Rg=1 \| L1=1 \| C2=2 \| tanque(L3=1,C3=1/2) \| RL=1'` |
| `bloques` | `lamina bloques --b '1 0 -1' --a '1 -0.5 0.25'` (direct form II; without `--a`, FIR) |
| `bode` (extras) | `--asintotas` (straight-line Bode, dashed) · `--pendientes` (writes each segment's dB/dec) · `--y -60:5` · `--cota '1,-3:−3'` |
| `asintotas` | `lamina asintotas '0.01:-80 1:0 100:-40' --suave --cota '1,0:-6@55,-12'`: a magnitude from its break points, no H(s), as an exam prints it. `--suave` rounds the corners (the peak sits a few dB under its corner, like a real response), `--rectas` keeps the lines, `--pendientes` labels them |
| `cuadripolo` | `lamina cuadripolo --fuente 'Ig, Rg' --carga abierto --v2` · `--fuente 'Vg, R01=150' --carga 'R02=50' --caja N --v1 --v2 --i1 --i2 --z1 Z_1`: a boxed two-port with its source (`Ig` with R in parallel, `Vg` with R in series) and its load (`RL=1`, `abierto`, `corto`) |
| `lattice` | `lamina lattice --za 'L=1' --zb 'C=2' --nodos` (symmetric Bartlett lattice; a bare name like `Z_a` draws a box) |
| `muestras` | `lamina muestras --b '1 0 0 0 -1' --a '1 -1' --valores` (h[n] of b/a) · `--h '1 -2 1' --centro 1 --desde -1` |
| `recorte` | `lamina recorte examen.pdf --pagina 1 --grilla` (the page with a 10 % grid, to pick the box) then `--caja 0.165,0.205,0.9,0.47 [--limpiar] [--tapar x0,y0,x1,y1]`: cuts a statement out of a scanned PDF or a photo, trims the white border, whitens photographed paper, covers grades. Raster PNG only (it is a copy, not a drawing) |
| `hoja` | a whole sheet from a file or stdin, below |
| `completar` | `lamina completar "$VAULT/UTN"`: draws the SVGs a note names but lacks (notes written from a cloud session carry only the commands; an SVG's name depends only on its command) |

**Ladder text.** Elements separated by `|`, alternating series/shunt from `--empieza s|p`
(default series). `s:` or `p:` in front forces the position (all-parallel Foster:
`'C=2 | p:L=2/9 | p:tanque(L1=2/15,C1=15/8)' --empieza p`). `L C R` with an optional
`=value`; `tanque(a,b)` is a parallel pair, `serie(a,b)` a series pair; `Rg=` at the start
draws the generator, `RL=` at the end the load. `--entrada 'Z(s)'` adds the input arrow.

Every plot (`bode`, `asintotas`, `curva`) takes `--cota 'X,Y:TEXT[@DX,DY]'` (repeatable): an
arrow pointing at (x, y) with its label, offset in points (default up-left).

**Exam statement, redrawn.** A sheet with the statement's text and its figures side by side:

```bash
lamina hoja <<'EOF'
# Final TC2 · 30/07/2025 · Ejercicio 1
Sintetice la transimpedancia $Z(s)=\frac{V_2}{I_g}=k\,\frac{P(s)}{Q(s)}$ de forma tal que…
@asintotas '0.01:-80 1:0 100:-40' --suave --cota '0.1,-40:-40' --cota '1,0:-6@55,-12' --y -85:5 & @cuadripolo --fuente 'Ig, Rg' --v2
**a.** (2 puntos) Realizar la síntesis gráfica…
EOF
```

Draw only what the statement shows: a slope label or a dashed asymptote the exam does not print
is a hint.

**Sheet.** The pizarrón note's Markdown plus `@` lines, so one text gives the chat image and the
note. Blocks: `# título`, `## sección`, `$$ … $$ ✔` (one line), paragraphs with `$x$`,
`- ítem`, `> [!warning|tip|note|success] título` boxes, tables, and `@tipo args` drawings
(`@a … & @b …` side by side).

```bash
lamina hoja --pizarron "$VAULT/UTN/<Materia>/pizarrón/Pizarrón — 2026-11-20.md" <<'EOF'
## Paso 2 · Residuos
$$ 2k_1=\lim_{s^2\to-4}\frac{(s^2+4)F(s)}{s}=-\frac{15}{2} $$ ✘
> [!warning] Dónde se rompió
> Un residuo negativo en una LC es imposible.
@polos --polos '0 ±2j' --ceros '±j ±3j'
EOF
```

Colors inside formulas by name: `\color{mal}{…}`, `bien`, `aviso`, `acento`, `vivo`.

## Tests

`uv run pytest`: every type in both themes, self-contained SVGs, cache, parsing, numbers
(Butterworth −3 dB at ω = 1), and the note contract (`docs/contrato.md`).

## Fonts

`src/lamina/fuentes/` bundles Latin Modern (GUST Font License, free to redistribute), so the
drawings look like the LaTeX summaries on any machine.
