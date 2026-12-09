# Guía de páginas del reporte de ventas

Referencia de estructura, estilo y medidas del reporte. **Resumen**, **Mercados** y **Clientes** están terminadas;
**Productos**, **Canales** y **Detalle** están implementadas en el PBIP de trabajo. Productos y Canales fueron revisadas
visualmente en Desktop; las interacciones indicadas abajo y la validación visual de Detalle siguen pendientes.

| Página | Estado | Pregunta que responde |
|---|---|---|
| 0. Resumen | ✅ Terminada | ¿Cómo va el negocio en general? |
| 1. Productos | Implementada | ¿Qué se vende y qué productos dejan margen? |
| 2. Mercados | ✅ Terminada | ¿Dónde se vende y qué mercados crecen? |
| 3. Canales | Implementada | ¿Cómo se comparan Internet y revendedores? |
| 4. Clientes | ✅ Terminada | ¿Quiénes compran por Internet y cuál es su perfil demográfico? |
| 5. Detalle | Implementada | ¿Cuáles son las cifras exactas? |

Documentos relacionados:
- [`GUIA_DASHBOARD.md`](GUIA_DASHBOARD.md): preparación del modelo y definición de las medidas.
- [`design/README.md`](design/README.md): imágenes del banner y posiciones.

---

## 1. Antes de empezar una página

### 1.1 Mantener la estructura compartida
Las páginas existentes comparten banner, fondo, navegador y filtros generales. Al mantenerlas, conservar esos objetos
y ajustar solo el contenido analítico que corresponda; no duplicar Resumen para reemplazar una página existente.

### 1.2 Sincronizar filtros
La sincronización debe comprobarse en **View → Sync slicers**. Año y Producto tienen grupos sincronizados en el PBIR;
Región y País aparecen como segmentadores, pero su sincronización entre páginas está pendiente de validación.

### 1.3 Textos del banner

| Página | Título | Subtítulo |
|---|---|---|
| Resumen | RESUMEN DE VENTAS | Visión general del desempeño por Internet y revendedores |
| Productos | PRODUCTOS | Qué se vende más y qué productos dejan mayor margen |
| Mercados | MERCADOS | Ventas por región y país |
| Canales | CANALES | Comparación entre ventas por Internet y por revendedores |
| Clientes | CLIENTES | Segmentación demográfica de compradores del canal Internet |
| Detalle | DETALLE DE VENTAS | Cifras por categoría, subcategoría y año |

"ADVENTURE WORKS" se mantiene igual en todas las páginas.

---

## 2. Estándar visual

Todas las páginas deben verse como parte del mismo sistema. Si un visual no cumple esto, se nota.

### 2.1 Colores

| Uso | Color |
|---|---|
| **Ventas Internet** (siempre) | `#7B2FF7` morado oscuro |
| **Ventas Revendedores** (siempre) | `#C77DFF` morado claro |
| Títulos y números | `#2A1B47` |
| Textos secundarios | `#8B7BA8` |
| Línea divisoria de títulos | `#C9B6EC` |
| Valor positivo / sube | `#14B8A6` verde |
| Valor negativo / baja | `#E0479E` rosa |
| Fondo de la página | `#F5F2FB` |
| Fondo de tarjetas y gráficos | `#FFFFFF` |

> **Regla clave:** Internet y Revendedores tienen **siempre** el mismo color en todos los gráficos de todas
> las páginas. El lector aprende el código de color una vez y lo reconoce en todo el reporte.

Para gráficos con una sola serie (por ejemplo, ventas por categoría), usar `#7B2FF7`.

### 2.2 Formato de cada visual

| Propiedad | Valor |
|---|---|
| Título | Segoe UI Semibold 11, color `#2A1B47`, centrado |
| Subtítulo | **Off** (o una aclaración breve, nunca el texto automático en inglés) |
| Divider del título | **On**, color `#C9B6EC` |
| Background | **On**, `#FFFFFF`, transparencia 0 % |
| Visual border | **On**, `#EDE4FF`, rounded corners **12** |
| Shadow | **On**, color `#3B0A80`, transparencia ~85 % |
| Data labels | Segoe UI 9–10, unidades **Millions** para montos grandes |
| Gridlines | `#EFE9F8` o **Off** |

Atajo: seleccionar un visual de la página Resumen → **Home → Format painter** (brocha) → clic en el
visual nuevo. Copia todo el formato.

### 2.3 Estructura de cada página

Todas las páginas siguen el mismo esqueleto vertical:

```
┌──────────────────────────────────────────┐
│ BANNER                                   │
├──────────────────────────────────────────┤
│ BARRA DE FILTROS (generales + propios)   │
├──────────────────────────────────────────┤
│ FILA DE KPI (3 a 6 tarjetas)             │
├──────────────────────────────────────────┤
│ GRÁFICO PRINCIPAL (ancho completo)       │
├────────────────────┬─────────────────────┤
│ GRÁFICO SECUNDARIO │ GRÁFICO SECUNDARIO  │
├────────────────────┴─────────────────────┤
│ TABLA / DETALLE (opcional)               │
└──────────────────────────────────────────┘
```

- Mismo margen izquierdo y derecho que el banner.
- Mismo espacio vertical entre bloques (el de la página Resumen).
- Visuales de una misma fila: **misma altura y misma posición Y** (Format → Align → Align top).
- Ajustar el alto del lienzo al contenido para no dejar espacio vacío al final
  (Format page → Canvas settings → Height).

---

## 3. Reglas de datos

1. **Usar siempre las medidas de `_Medidas`.** Nunca arrastrar columnas numéricas de las tablas de hechos
   (`SalesAmount`, `OrderQuantity`, etc.) directo a un visual. Si falta un cálculo, se crea una medida
   nueva (sección 6).
2. **Filtros que solo afectan a un canal.** Algunas dimensiones están conectadas a una sola tabla de ventas:

   | Dimensión | Filtra Internet | Filtra Revendedores |
   |---|---|---|
   | Fecha, Territorio, Producto, Promoción, Moneda | ✅ | ✅ |
   | `DimCustomer` (clientes) | ✅ | ❌ |
   | `DimReseller`, `DimEmployee` | ❌ | ✅ |

   Un filtro de `DimReseller` (por ejemplo, tipo de revendedor) **no** filtra las ventas por Internet. Por eso
   esos filtros van solo en la página Canales y junto a visuales que usan medidas de revendedores. Nunca
   combinarlos con `Ventas Totales`.
3. **Para filtrar por país o región, usar `DimSalesTerritory`.** `DimGeography` es la dirección del cliente o
   del revendedor, no el territorio de la venta.
4. **Años incompletos.** Los datos van del **30/05/2022** al **29/06/2025** (revendedores hasta el
   **30/04/2025**). 2022 y 2025 no son años completos:
   - Para crecimiento usar `% Crecimiento Comparable`, **no** `% Crecimiento Anual`.
   - En gráficos de tendencia, agregar la nota *"Datos disponibles hasta junio de 2025"*.
5. **Meses:** usar `DimDate[SpanishMonthName]` (ordenado por `MonthNumberOfYear`).

---

## 4. Medidas disponibles (`_Medidas`)

Todas tienen formato aplicado. Las de la carpeta *Auxiliares* están ocultas y no se usan en visuales.

| Carpeta | Medida | Qué calcula |
|---|---|---|
| 01 Ventas | `Ventas Internet` | Ventas del canal Internet |
| | `Ventas Revendedores` | Ventas del canal revendedores |
| | `Ventas Totales` | Internet + revendedores |
| | `% Ventas Internet` | Participación de Internet en el total |
| | `% Participación` | Participación de cada país sobre el total visible |
| 02 Rentabilidad | `Costo Total` | Costo de producto de ambos canales |
| | `Margen Bruto` | Ventas − costo |
| | `% Margen Bruto` | Margen sobre ventas |
| | `% Margen Internet` | Margen sobre ventas, solo canal Internet |
| | `% Margen Revendedores` | Margen sobre ventas, solo canal revendedores |
| | `Descuentos` | Monto descontado por promociones (ambos canales) |
| 03 Operacion | `Órdenes` | Pedidos distintos (ambos canales) |
| | `Ticket Promedio` | Ventas ÷ órdenes |
| | `Ticket Internet` | Ventas Internet ÷ órdenes distintas de Internet |
| | `Unidades Vendidas` | Cantidad de unidades |
| | `Clientes` | Clientes distintos (solo Internet) |
| | `Ventas por Cliente` | Ventas Internet ÷ clientes distintos |
| | `Ingreso Anual Promedio` | Promedio de `DimCustomer[YearlyIncome]` |
| | `Países Activos` | Países con ventas mayores a 0 |
| | `Revendedores Activos` | Revendedores con compras |
| 04 Tiempo | `Ventas Periodo Actual` | Ventas del período, recortado al rango comparable |
| | `Ventas Periodo Anterior` | Mismo período, un año antes |
| | `% Crecimiento Comparable` | Crecimiento real (**usar esta**) |
| | `Ventas Acumuladas Año` | Acumulado desde enero |
| | `Ventas Año Anterior`, `% Crecimiento Anual` | Versión antigua, no recomendada |
| 05 Títulos dinámicos | `Título Ventas` | "Ventas 2024" / "Ventas todos los años" |
| | `Crecimiento Texto` | "▲ 38.2% vs mismo período año anterior" |
| | `Color Crecimiento` | Color verde, rosa o gris para el texto anterior |
| | `Total Anillo` | Total en texto para el centro de anillos |

---

## 5. Páginas

### 0. Resumen ✅ (referencia)

**Objetivo:** en 10 segundos, saber cómo va el negocio.

| Bloque | Contenido |
|---|---|
| KPI | Ventas Totales (+ `Crecimiento Texto`), Margen Bruto (+ `% Margen Bruto`), Órdenes, Ticket Promedio, Clientes, % Ventas Internet |
| Principal | Línea: ventas mensuales por canal |
| Secundarios | Anillo: ventas por canal · Barras apiladas: ventas por región |

Cualquier duda de formato, copiar de esta página.

---

### 1. Productos

**Objetivo:** identificar qué productos y categorías generan las ventas y cuáles generan **ganancia**.
Vender mucho no significa ganar mucho: esta página separa volumen de rentabilidad.

**Preguntas que responde:**
- ¿Qué categoría y subcategoría venden más?
- ¿Cuáles son los 10 productos más vendidos?
- ¿Hay productos que venden mucho pero con poco margen (o al revés)?
- ¿Cómo cambia la mezcla de categorías entre años?

**Filtros:** los 4 generales + **Subcategoría** (`DimProductSubcategory[EnglishProductSubcategoryName]`,
selección múltiple).

**KPI (4 tarjetas):**

| Tarjeta | Medida | Etiqueta de referencia |
|---|---|---|
| Ventas | `Ventas Totales` | — |
| Unidades vendidas | `Unidades Vendidas` | — |
| Margen | `% Margen Bruto` | — |
| Precio promedio | `Precio Promedio` | — |

**Visuales:**

| Bloque | Visual | Configuración | Qué muestra |
|---|---|---|---|
| Principal | **Columnas agrupadas** | Eje: `DimProductCategory[EnglishProductCategoryName]` · Valores: `Ventas Totales` · Tooltips: `% Margen Bruto`, `Unidades Vendidas` | Ventas por categoría. La definición PBIR revisada no incluye subcategoría en el eje. |
| Secundario izq. | **Barras horizontales (Top 10)** | Eje Y: `DimProduct[EnglishProductName]` · Eje X: `Ventas Totales` · Filtro del visual: *Top N* = 10 por `Ventas Totales` | Los productos estrella |
| Secundario der. | **Dispersión (Scatter)** | X: `Ventas Totales` · Y: `% Margen Bruto` · Values: `EnglishProductSubcategoryName` · Size: `Unidades Vendidas` | Arriba a la derecha: venden y ganan. Abajo a la derecha: venden pero no ganan. |
| Detalle | **Matriz** | Filas: Categoría → Subcategoría · Columnas: `CalendarYear` · Valores: `Ventas Totales`, `% Margen Bruto` | Evolución anual; el PBIR configura margen condicional. Barras de datos en ventas no están verificadas. |

**Estado de validación:** Productos fue revisada visualmente en Desktop. Revisar los filtros heredados; las líneas de promedio
no están documentadas como implementadas y la matriz no tiene barras de datos verificadas.

---

### 2. Mercados ✅

**Objetivo:** entender la distribución geográfica de las ventas y qué mercados crecen o pierden peso.

**Preguntas que responde:**
- ¿Qué país y región venden más?
- ¿En qué mercados pesa más Internet y en cuáles los revendedores?
- ¿Qué mercados tienen mejor margen?
- ¿Qué mercados crecen más respecto del año anterior?

**Filtros:** los 4 generales + **Región específica** (`DimSalesTerritory[SalesTerritoryRegion]`).

**KPI (4 tarjetas):**

| Tarjeta | Medida |
|---|---|
| Ventas | `Ventas Totales` (+ `Crecimiento Texto`) |
| Países con ventas | `Países Activos` *(sugerida)* |
| Clientes | `Clientes` |
| Revendedores | `Revendedores Activos` |

**Visuales:**

| Bloque | Visual | Configuración | Qué muestra |
|---|---|---|---|
| Principal | **Mapa** (o *Filled map*) | Location: `SalesTerritoryCountry` · Bubble size: `Ventas Totales` · Tooltips: `% Margen Bruto`, `% Ventas Internet` | Dónde está el negocio |
| Secundario izq. | **Barras apiladas horizontales** | Eje Y: `SalesTerritoryCountry` · Eje X: `Ventas Internet`, `Ventas Revendedores` | Mezcla de canal por país |
| Secundario der. | **Columnas agrupadas** | Eje X: `SalesTerritoryGroup` · Valores: `Ventas Periodo Actual`, `Ventas Periodo Anterior` | Crecimiento por región, comparando períodos equivalentes |
| Detalle | **Tabla** | `SalesTerritoryCountry`, `Ventas Totales`, `% Participación` *(sugerida)*, `% Margen Bruto`, `% Crecimiento Comparable`, `Clientes`, `Revendedores Activos` | Ranking de mercados. Formato condicional verde/rosa en `% Crecimiento Comparable` |

**Nota técnica:** el mapa requiere que *Map and filled map visuals* esté habilitado en
File → Options → Security. Si no se puede usar, reemplazarlo por barras horizontales ordenadas.

---

### 3. Canales

**Objetivo:** comparar los dos modelos de negocio. Internet vende a **personas** (muchas órdenes chicas);
revendedores vende a **empresas** (pocas órdenes grandes). Esta página explica esa diferencia.

**Preguntas que responde:**
- ¿Qué canal vende más y cuál crece más?
- ¿Cómo cambia el ticket promedio entre canales?
- ¿Qué tipos de revendedor y qué vendedores generan más ventas?
- ¿Qué peso tienen los descuentos y promociones?
- ¿Por qué el canal de revendedores casi no deja margen? (ver *Análisis del margen por canal*)

**Filtros:** los 4 generales + **Tipo de revendedor** (`DimReseller[BusinessType]`) + **Tipo de promoción**
(`DimPromotion[EnglishPromotionType]`).

> ⚠️ El filtro *Tipo de revendedor* solo corresponde a visuales de revendedores. La interacción de BusinessType y Empleado
> con KPI/series de Internet debe comprobarse en Desktop. Se detectaron filtros heredados en los visuales de BusinessType y empleados;
> revisar también esos filtros y la sincronización de Región y País antes de dar las interacciones por correctas.

**KPI (comparación lado a lado):**

| Internet | Revendedores |
|---|---|
| `Ventas Internet` | `Ventas Revendedores` |
| `Ticket Internet` | `Ticket Revendedores` |
| `Clientes` | `Revendedores Activos` |
| `Ventas por Cliente` | `Ventas por Revendedor` |

Organizar las tarjetas en dos columnas, cada una con el color de su canal en la línea divisoria del título.

**Visuales:**

| Bloque | Visual | Configuración | Qué muestra |
|---|---|---|---|
| Principal | **Área apilada 100 %** | Eje X: `CalendarYear` → `SpanishMonthName` · Valores: `Ventas Internet`, `Ventas Revendedores` | Cómo cambia la participación de cada canal en el tiempo |
| Secundario izq. | **Barras horizontales** | Eje Y: `BusinessType` · Eje X: `Ventas Revendedores` | Qué tipo de revendedor compra más |
| Secundario der. | **Barras horizontales (Top 10)** | Eje Y: `DimEmployee[FirstName]` y `LastName` · Eje X: `Ventas Revendedores` | Mejores vendedores |
| Detalle | **Tabla (Top 15)** | `DimReseller[ResellerName]`, `BusinessType`, `Ventas Revendedores`, `Órdenes Revendedores`, `% Margen Revendedores` | Principales revendedores |

**Medida de margen del canal:**
```DAX
% Margen Revendedores =
DIVIDE (
    [Ventas Revendedores] - SUM ( FactResellerSales[TotalProductCost] ),
    [Ventas Revendedores]
)
```
Calcula el margen bruto porcentual del canal de revendedores; su formato es porcentaje. No hay visual de descuentos.

#### Análisis del margen por canal

El margen total del negocio (11.4 %) oculta que los dos canales se comportan de forma opuesta. Cifras obtenidas
del datamart tras la recarga con SCD Tipo 2 (costo histórico del producto a la fecha de cada venta):

| Canal | Ventas | Margen bruto | % Margen |
|---|---|---|---|
| Internet | $29.4M (27 %) | $12.1M | **41.1 %** |
| Revendedores | $80.5M (73 %) | $0.5M | **0.6 %** |

Margen de revendedores por año: 2022 **4.0 %**, 2023 **1.4 %**, 2024 **−0.8 %**, 2025 **−0.2 %** (año parcial).
Internet se mantiene estable entre 40 % y 42 % todos los años.

**Por qué revendedores casi no deja margen (tres causas, de mayor a menor peso):**

1. **El precio mayorista es casi igual al costo.** Internet cobra el 100 % del precio de lista y su costo equivale al
   58.9 % de la venta. A los revendedores se les cobra en promedio el **58.9 % del precio de lista**, por lo que el costo
   representa el **99.4 %** de lo vendido. Es una decisión del canal: Adventure Works gana volumen y presencia en tiendas,
   y el margen queda en manos del revendedor.
2. **Las bicicletas, que son la mayor parte del canal, se venden bajo costo.**

   | Categoría (revendedores) | Ventas | % Margen |
   |---|---|---|
   | Bikes | $66.3M (82 %) | −1.5 % |
   | Components | $11.8M | 8.8 % |
   | Clothing | $1.8M | 13.1 % |
   | Accessories | $0.6M | 34.3 % |

   Las subcategorías con más pérdida son **Touring Bikes (−11.8 %)** y **Road Bikes (−4.0 %)**.
3. **Las promociones vuelven negativo un margen que ya era mínimo.** Las ventas sin descuento ($75.1M) dejan
   +3.1 %; las ventas con descuento ($5.4M) dejan **−33.7 %**. En 2024 hubo 10 351 líneas vendidas bajo costo que
   restaron $1.78M, más de lo que aportaron las líneas rentables ($1.51M).

**Conclusión para presentar:** *Internet es el canal de la ganancia; revendedores es el canal del volumen.*

**Visuales recomendados para esta sección:**

| Bloque | Visual | Configuración | Qué muestra |
|---|---|---|---|
| KPI | **Dos tarjetas** lado a lado | `% Margen Internet` · `% Margen Revendedores` | El contraste 41 % vs 0.6 % de un vistazo |
| Tendencia | **Gráfico de líneas** | Eje X: `CalendarYear` · Valores: `% Margen Internet`, `% Margen Revendedores` | Revendedores cae a negativo mientras Internet se mantiene |
| Explicación | **Árbol de descomposición** (*Decomposition tree*) | Analizar: `% Margen Revendedores` · Explicar por: `EnglishProductCategoryName` → `EnglishProductSubcategoryName` → `DimPromotion[EnglishPromotionType]` | El usuario navega hasta encontrar dónde se pierde el margen |
| Detalle | **Barras horizontales** | Eje Y: `EnglishProductSubcategoryName` · Eje X: `% Margen Revendedores` · Formato condicional: rosa `#E0479E` si es negativo, verde `#14B8A6` si es positivo | Qué subcategorías venden bajo costo |
| Cierre | **Cuadro de texto** | Texto fijo con la conclusión anterior | El mensaje que debe llevarse quien lee el reporte |

> ⚠️ Estas cifras corresponden a los datos actuales. Si el ETL cambia (por ejemplo, la lógica de costos), recalcular
> antes de presentarlas. El árbol de descomposición solo debe usar medidas de revendedores, porque `DimPromotion`
> y la categoría filtran ambos hechos pero el análisis es del canal de revendedores.

---

### 4. Clientes (Internet) ✅

**Objetivo:** conocer el perfil demográfico y socioeconómico de los compradores B2C (canal Internet) usando los atributos parseados de `DimCustomer` (`Person.Person.Demographics`).

**Preguntas que responde:**
- ¿Qué ocupaciones y niveles educativos generan más ventas por Internet?
- ¿Cómo se distribuyen las ventas según nivel de ingresos (`YearlyIncome`) y distancia al trabajo (`CommuteDistance`)?
- ¿Hay diferencia en compras o ticket promedio por género, estado civil, número de hijos o vivienda propia?

**Filtros:** los 4 generales + **Género** (`DimCustomer[Gender]`) + **Estado civil** (`DimCustomer[MaritalStatus]`) + **Vivienda propia** (`DimCustomer[HouseOwnerFlag]`).

> ⚠️ **Regla 3.2:** `DimCustomer` solo está conectada a `FactInternetSales`. Todos los visuales y KPI de esta página deben usar exclusivamente medidas del canal Internet (`Ventas Internet`, `Clientes`, `Ticket Internet`, `Ventas por Cliente`, `% Margen Internet`) — nunca `Ventas Totales` ni `Ventas Revendedores`. Usar siempre el color del canal Internet (`#7B2FF7`).

**KPI (4 tarjetas):**

| Tarjeta | Medida | Etiqueta de referencia |
|---|---|---|
| Ventas Internet | `Ventas Internet` | — |
| Clientes | `Clientes` | — |
| Ticket Internet | `Ticket Internet` *(sugerida, sección 6)* | — |
| Ventas por Cliente | `Ventas por Cliente` *(sugerida, sección 6)* | `Ingreso Anual Promedio` *(sugerida)* |

**Visuales:**

| Bloque | Visual | Configuración | Qué muestra |
|---|---|---|---|
| Principal | **Columnas agrupadas** | Eje X: `DimCustomer[EnglishOccupation]` · Eje Y: `Ventas Internet` (color `#7B2FF7`) · Tooltips: `Clientes`, `Ticket Internet` | Qué perfiles laborales compran más (ej. *Professional*, *Skilled Manual*, *Management*) |
| Secundario izq. | **Barras horizontales** | Eje Y: `DimCustomer[EnglishEducation]` · Eje X: `Ventas Internet` | Peso de cada nivel educativo en las ventas B2C |
| Secundario der. | **Barras horizontales** | Eje Y: `DimCustomer[CommuteDistance]` · Eje X: `Ventas Internet` | Relación entre distancia de desplazamiento y compra de bicicletas/accesorios |
| Detalle | **Matriz** | Filas: `EnglishOccupation` → `EnglishEducation` · Columnas: `DimCustomer[Gender]` (o `MaritalStatus`) · Valores: `Clientes`, `Ventas Internet`, `Ticket Internet` | Segmentación cruzada con barras de datos en `Ventas Internet` |

**Visual adicional opcional:** columnas por `DimCustomer[YearlyIncome]` (ordenado ascendente) con `Ventas Internet` y `Clientes`, o por `DimCustomer[TotalChildren]`.

---

### 5. Detalle

**Objetivo:** dar las cifras exactas para quien necesita verificar o exportar números. Es la página de
consulta, no de análisis.

**Filtros:** los cuatro segmentadores generales. El de período incluye año, `Trimestre`, mes y fecha; no se agrega un
segmentador de trimestre separado. La interacción y sincronización requieren comprobación en Desktop.

**Contenido:** una **matriz** de ancho completo:

| Configuración | Valor |
|---|---|
| Filas | `EnglishProductCategoryName` → `EnglishProductSubcategoryName` → `EnglishProductName` |
| Columnas | `CalendarYear` |
| Valores | `Ventas Totales`, `Unidades Vendidas`, `% Margen Bruto` |
| Formato | El PBIR incluye formato condicional de fondo en `% Margen Bruto` y subtotales de filas/columnas. Las barras de datos en ventas y el total general requieren comprobación en Desktop. |

**Pendiente de validación:** la página no declara campos de drillthrough en PBIR. No documentar esta función como disponible
hasta configurarla y probarla en Power BI Desktop. La legibilidad y el comportamiento de expansión de la matriz también requieren
validación visual en Desktop.

---

### Página extra opcional: Tooltip

Una página pequeña que aparece al pasar el mouse sobre un gráfico.

1. Nueva página → Format page → Canvas settings → Type: **Tooltip**.
2. Tres tarjetas: `Ventas Totales`, `% Margen Bruto`, `Órdenes`.
3. Format page → Page information → **Allow use as tooltip: On**.
4. En cada gráfico: General → Tooltips → Type: **Report page** → elegir esta página.

---

## 6. Medidas sugeridas (por crear)

> ✅ No quedan medidas pendientes. `Descuentos` y `% Margen Internet` ya se crearon en `_Medidas`
> (carpeta 02 Rentabilidad) y se validaron contra el datamart: `% Margen Internet` da 40.2 %, 40.7 %, 41.6 % y 41.4 %
> para 2022–2025.

| Medida | Carpeta | Formato | DAX |
|---|---|---|---|
| `Descuentos` | 02 Rentabilidad | Moneda | `SUM ( FactInternetSales[DiscountAmount] ) + SUM ( FactResellerSales[DiscountAmount] )` |
| `% Margen Internet` | 02 Rentabilidad | Porcentaje | `DIVIDE ( [Ventas Internet] - SUM ( FactInternetSales[TotalProductCost] ), [Ventas Internet] )` |

El modelo de trabajo contiene 36 medidas (29 originales y 7 incorporadas durante el desarrollo). Medidas añadidas disponibles:
`Precio Promedio` (`DIVIDE ( [Ventas Totales], [Unidades Vendidas] )`),
`Órdenes Revendedores` (`DISTINCTCOUNT ( FactResellerSales[SalesOrderNumber] )`),
`Ticket Revendedores` (`DIVIDE ( [Ventas Revendedores], [Órdenes Revendedores] )`),
`Ventas por Revendedor` (`DIVIDE ( [Ventas Revendedores], [Revendedores Activos] )`) y `% Margen Revendedores`
(`DIVIDE ( [Ventas Revendedores] - SUM ( FactResellerSales[TotalProductCost] ), [Ventas Revendedores] )`).
En TMDL, las cuatro primeras tienen formato moneda salvo Órdenes Revendedores, que es entero; `% Margen Revendedores` es porcentaje.

Reglas para cualquier medida nueva:
1. Se crea en `_Medidas`, nunca en otra tabla.
2. Lleva **carpeta** (Display folder), **formato** y una **descripción** corta.
3. Reutiliza medidas existentes (`[Ventas Totales]`) en vez de repetir `SUM(...)`.
4. Usa `DIVIDE` en lugar de `/` para evitar errores de división por cero.
5. Se avisa al equipo cuando se crea, para que nadie haga una duplicada con otro nombre.

---

## 7. Usar IA con el MCP de Power BI

Para medidas complejas, revisar el modelo o hacer cambios en lote, se puede usar un asistente de IA
(por ejemplo, Claude Code) conectado a Power BI Desktop mediante el **Power BI Modeling MCP** de Microsoft.

### 7.1 Qué puede y qué no puede hacer

| ✅ Puede | ❌ No puede |
|---|---|
| Crear, editar y documentar medidas | Crear o mover visuales |
| Probar medidas con consultas DAX antes de crearlas | Diseñar páginas |
| Revisar relaciones, columnas y formatos | Cambiar el banner, los colores de un gráfico, etc. |
| Aplicar formatos y carpetas a muchas medidas a la vez | Reemplazar el criterio de negocio del equipo |

El MCP trabaja sobre el **modelo semántico** (tablas, relaciones, medidas). El diseño de las páginas se hace
a mano en Power BI Desktop.

### 7.2 Configuración (una sola vez)

1. Tener instalado **Node.js** (para `npx`).
2. Registrar el servidor en Claude Code:
   ```powershell
   claude mcp add powerbi-modeling -- npx -y "@microsoft/powerbi-modeling-mcp@latest" --start
   ```
3. La primera vez, el servidor pide aceptar el **EULA** de Microsoft
   (<https://go.microsoft.com/fwlink/?LinkId=2381247>). Cada persona debe leerlo y aceptarlo por su cuenta.

### 7.3 Flujo de trabajo

1. Abrir `visualization.pbix` (o el `.pbip`) en Power BI Desktop.
2. Pedirle a la IA: *"Conéctate a mi Power BI Desktop abierto"*. Detecta la instancia local.
3. Pedir el cambio con contexto concreto. Ejemplos:
   - *"Crea en `_Medidas` la medida `Ticket Internet` según `powerbi/GUIA_PAGINAS.md`, carpeta 03 Operacion,
     formato moneda. Pruébala antes con una consulta DAX por año."*
   - *"Necesito una medida que muestre el ranking de cada producto por ventas dentro de su categoría,
     respetando los filtros. Propón el DAX, pruébalo y explícame el resultado antes de crearla."*
   - *"Revisa el modelo e indícame si hay medidas sin formato o sin carpeta."*
4. **Revisar lo que propone antes de aceptar.** Pedir siempre que pruebe la medida con datos reales y que
   muestre el resultado.
5. Guardar en Power BI Desktop (**Ctrl+S**). Los cambios del MCP quedan en el modelo abierto, no en el archivo,
   hasta guardar.
6. Hacer commit y avisar al equipo qué medidas se agregaron.

### 7.4 Reglas para trabajar con IA

- **Una sola persona modifica el modelo a la vez.** Dos personas creando medidas en copias distintas del
  archivo terminan en conflicto.
- **No cambiar relaciones** sin acordarlo con el equipo: un cambio de relación modifica los números de
  todas las páginas.
- **Pedir explicación, no solo código.** Si no se entiende por qué la medida funciona, no se va a poder
  defender en la presentación.
- **Desconfiar de números sorprendentes.** Si una medida da un resultado raro (como el −54 % de 2025 con la
  medida antigua), revisar la lógica antes de mostrarlo.

---

## 8. Checklist por página

Antes de dar una página por terminada:

- [ ] Creada duplicando Resumen, con título y subtítulo correctos
- [ ] Filtros generales sincronizados; filtros propios con nombres en español
- [ ] Todos los visuales usan medidas de `_Medidas`
- [ ] Internet `#7B2FF7` y Revendedores `#C77DFF` en todos los gráficos
- [ ] Títulos con el mismo formato; subtítulos automáticos desactivados
- [ ] Visuales alineados, mismo margen que el banner, sin espacio vacío al final
- [ ] Probada con: todos los años, un año (2024), una región y una categoría
- [ ] Ningún número contradice a otra página (por ejemplo, el total de Ventas es igual en todas)
- [ ] Guardado y commit realizado
