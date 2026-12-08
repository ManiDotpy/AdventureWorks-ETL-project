# Diseño del reporte Power BI

Fondo de página desplazable (banner + 5 secciones) y tema morado para `visualization.pbix`.
La página se ve como una web: se baja con la rueda del mouse.

| Archivo | Uso |
|---|---|
| `background.png` | Fondo de la página (2560×4480, para lienzo 1280×2240) |
| `layout-preview.png` | Vista previa con etiquetas de cada espacio |
| `adventureworks-purple.json` | Tema de Power BI (colores, visuales sin fondo) |
| `background.html` | Fuente editable; abrir con `?preview` para ver etiquetas |

## Banner editable (recomendado)

El banner se arma en capas; los textos son cuadros de texto nativos de Power BI.

| Capa | Archivo / contenido | X | Y | Ancho | Alto |
|---|---|---|---|---|---|
| Fondo del banner | `banner-bg.png` | 16 | 12 | 1248 | 112 |
| Logo | `logo-white.png` | 40 | 28 | 190 | 78 |
| Texto 1 | ADVENTURE WORKS (10 pt, `#E3C8FF`) | 266 | 24 | 400 | 32 |
| Texto 2 | Reporte de Ventas (22 pt negrita, blanco) | 264 | 44 | 600 | 48 |
| Texto 3 | Ventas por Internet y Revendedores (10 pt, `#D7B8FF`) | 266 | 88 | 500 | 30 |

Fuente de las imágenes: `banner.html?part=bg` y `banner.html?part=logo`
(renderizar con `--default-background-color=00000000` para conservar la transparencia).

## Fondo completo de imagen (alternativa)

1. **Vista → Temas → Buscar temas** → `adventureworks-purple.json`.
2. **Formato de página → Configuración del lienzo**: Tipo **Personalizado**, ancho **1280**, alto **2240**.
3. **Fondo del lienzo → Imagen** → `background.png`, ajuste **Ajustar**, transparencia **0 %**.
4. **Vista → Vista de página → Ajustar al ancho** (así aparece la barra para bajar).

## Posiciones de los visuales (X, Y, ancho, alto)

| Sección | Visual | X | Y | Ancho | Alto |
|---|---|---|---|---|---|
| Filtros | 4 segmentaciones | 32 / 344 / 656 / 968 | 144 | 280 | 48 |
| 01 Indicadores | 6 tarjetas | 24 / 234 / 444 / 654 / 864 / 1074 | 274 | 182 | 90 |
| 02 Tendencia | Gráfico de líneas | 28 | 454 | 1224 | 336 |
| 03 Composición | Barras (izq.) / Anillo (der.) | 28 / 658 | 884 | 594 | 356 |
| 04 Productos y mercados | Top 10 (izq.) / Mapa (der.) | 28 / 658 | 1334 | 594 | 376 |
| 05 Detalle | Matriz | 28 | 1804 | 1224 | 356 |

## Regenerar los PNG

```powershell
$edge = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
$url  = ([Uri](Resolve-Path .\background.html).Path).AbsoluteUri
& $edge --headless=new --hide-scrollbars --allow-file-access-from-files --force-device-scale-factor=2 --window-size=1280,2240 --screenshot="$PWD\background.png" $url
```
