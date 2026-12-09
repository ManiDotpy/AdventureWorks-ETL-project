# Guía del dashboard de ventas (Power BI)

Guía paso a paso para construir el reporte sobre el data mart AdventureWorks.
Las expresiones y configuraciones descritas deben contrastarse con el modelo abierto cuando se realicen cambios;
la presencia de un visual en PBIR no confirma su funcionamiento ni su validación visual en Power BI Desktop.

Para la estructura detallada de cada página y el uso de IA con el MCP, ver [`GUIA_PAGINAS.md`](GUIA_PAGINAS.md).

**Orden de trabajo:** 1. Preparar el modelo → 2. Tabla de medidas → 3. Medidas → 4. Páginas → 5. Detalles finales.

---

## 0. Conceptos antes de empezar

| Concepto | Qué es | ¿Lo necesitás? |
|---|---|---|
| **Medida** | Un cálculo DAX que se evalúa según los filtros (ej. ventas del año elegido). No ocupa espacio. | ✅ Sí, para todos los KPI |
| **Columna calculada** | Una columna nueva calculada fila por fila y guardada en la tabla. | ❌ Casi nunca. Usá medidas. |
| **Tabla de medidas** | Una tabla vacía cuyo único fin es guardar las medidas ordenadas en carpetas. | ✅ Sí, buena práctica |
| **Vistas (SQL)** | Consultas guardadas en la base de datos. | ❌ No. Tu ETL ya entrega un esquema estrella limpio. |

> Regla de oro: **nunca arrastres una columna numérica directo a un visual** (ej. `SalesAmount`).
> Siempre usá una medida. Así el cálculo está en un solo lugar y se reutiliza.

---

## 1. Preparar el modelo

### 1.1 Desactivar la fecha automática
**Archivo → Opciones y configuración → Opciones → Archivo actual → Carga de datos** →
destildar **Fecha y hora automáticas**.
Elimina las 6 tablas ocultas `LocalDateTable_*` que agrandan el modelo y confunden.

### 1.2 Marcar `DimDate` como tabla de fechas
Vista de **Tabla** → seleccionar `DimDate` → **Herramientas de tabla → Marcar como tabla de fechas** →
columna `FullDateAlternateKey`.
Obligatorio para que funcionen las medidas de inteligencia de tiempo (año anterior, acumulado).

### 1.3 Relaciones de fecha ✅ (ya hecho)
Ambas tablas de ventas usan `OrderDateKey` como relación activa con `DimDate`.

### 1.4 Relaciones de territorio y revendedor
Hoy el territorio llega a las ventas por un camino indirecto (empleado o geografía del cliente).
En **Inicio → Administrar relaciones**:

1. **Desactivar** `DimEmployee (SalesTerritoryKey)` → `DimSalesTerritory`.
2. **Desactivar** `DimGeography (SalesTerritoryKey)` → `DimSalesTerritory`.
3. **Activar** `FactInternetSales (SalesTerritoryKey)` → `DimSalesTerritory`.
4. **Activar** `FactResellerSales (SalesTerritoryKey)` → `DimSalesTerritory`.
5. **Activar** `FactResellerSales (ResellerKey)` → `DimReseller`.

Primero desactivar, después activar (Power BI no permite dos caminos activos a la vez).

### 1.5 Limpieza de columnas
- **Ocultar las claves** (`...Key`, `...AlternateKey`) en todas las tablas: clic derecho → *Ocultar en la vista de informe*. El usuario final no las necesita.
- **Ocultar las columnas numéricas de las tablas de hechos** una vez creadas las medidas (`SalesAmount`, `TotalProductCost`, etc.).
- `DimDate[CalendarYear]`, `CalendarQuarter`, `MonthNumberOfYear` → **Herramientas de columnas → Resumen: No resumir**.
- `DimDate[SpanishMonthName]` → **Ordenar por columna → `MonthNumberOfYear`** (si no, los meses salen en orden alfabético).

---

## 2. Crear la tabla de medidas

1. **Inicio → Especificar datos** (Enter data).
2. Nombre: `_Medidas` (el guion bajo la deja primera en la lista). No escribas nada en la tabla. **Cargar**.
3. Cada medida nueva: seleccionar `_Medidas` → **Nueva medida**, pegar la fórmula.
4. Cuando tenga al menos una medida, borrar la columna `Column1`: la tabla pasa a tener el ícono de calculadora.
5. Para ordenar en carpetas: seleccionar la medida → panel **Propiedades** → **Carpeta para mostrar**.
6. Formato: seleccionar la medida → **Herramientas de medición → Formato**.

---

## 3. Medidas

### 📁 01 Ventas
```DAX
Ventas Internet = SUM ( FactInternetSales[SalesAmount] )
```
```DAX
Ventas Revendedores = SUM ( FactResellerSales[SalesAmount] )
```
```DAX
Ventas Totales = [Ventas Internet] + [Ventas Revendedores]
```
```DAX
% Ventas Internet = DIVIDE ( [Ventas Internet], [Ventas Totales] )
```
Formato: moneda `$` sin decimales; el `%` como porcentaje con 1 decimal.

### 📁 02 Rentabilidad
```DAX
Costo Total =
SUM ( FactInternetSales[TotalProductCost] ) + SUM ( FactResellerSales[TotalProductCost] )
```
```DAX
Margen Bruto = [Ventas Totales] - [Costo Total]
```
```DAX
% Margen Bruto = DIVIDE ( [Margen Bruto], [Ventas Totales] )
```

Medida incorporada para el canal de revendedores:
```DAX
% Margen Revendedores =
DIVIDE (
    [Ventas Revendedores] - SUM ( FactResellerSales[TotalProductCost] ),
    [Ventas Revendedores]
)
```
Formato: porcentaje. Calcula el margen bruto porcentual de las ventas de revendedores.

### 📁 03 Operación
```DAX
Órdenes =
DISTINCTCOUNT ( FactInternetSales[SalesOrderNumber] )
    + DISTINCTCOUNT ( FactResellerSales[SalesOrderNumber] )
```
```DAX
Ticket Promedio = DIVIDE ( [Ventas Totales], [Órdenes] )
```
```DAX
Unidades Vendidas =
SUM ( FactInternetSales[OrderQuantity] ) + SUM ( FactResellerSales[OrderQuantity] )
```
```DAX
Clientes = DISTINCTCOUNT ( FactInternetSales[CustomerKey] )
```
```DAX
Revendedores Activos = DISTINCTCOUNT ( FactResellerSales[ResellerKey] )
```
Medidas incorporadas: `Precio Promedio = DIVIDE ( [Ventas Totales], [Unidades Vendidas] )`,
`Órdenes Revendedores = DISTINCTCOUNT ( FactResellerSales[SalesOrderNumber] )`,
`Ticket Revendedores = DIVIDE ( [Ventas Revendedores], [Órdenes Revendedores] )` y
`Ventas por Revendedor = DIVIDE ( [Ventas Revendedores], [Revendedores Activos] )`.
Las tres medidas monetarias tienen formato moneda; `Órdenes Revendedores`, entero.

### 📁 04 Tiempo (requiere el paso 1.2)
```DAX
Ventas Año Anterior =
CALCULATE ( [Ventas Totales], SAMEPERIODLASTYEAR ( DimDate[FullDateAlternateKey] ) )
```
```DAX
% Crecimiento Anual =
DIVIDE ( [Ventas Totales] - [Ventas Año Anterior], [Ventas Año Anterior] )
```
```DAX
Ventas Acumuladas Año = TOTALYTD ( [Ventas Totales], DimDate[FullDateAlternateKey] )
```

#### Crecimiento comparable (recomendado para las tarjetas)
`% Crecimiento Anual` compara años calendario completos, pero los datos no cubren años completos.
`% Crecimiento Comparable` compara solo el **mismo período** en ambos años, recortado a las fechas
con datos de los dos canales (30/05/2022 – 30/04/2025). Medidas creadas en el modelo:

| Medida | Carpeta | Uso |
|---|---|---|
| `Inicio Datos`, `Fin Datos` | 04 Tiempo\Auxiliares (ocultas) | Rango con datos en ambos canales |
| `Ventas Periodo Actual` | 04 Tiempo | Ventas del período elegido, recortado al rango comparable |
| `Ventas Periodo Anterior` | 04 Tiempo | Mismo período, un año antes |
| `% Crecimiento Comparable` | 04 Tiempo | Crecimiento real entre ambos |
| `Crecimiento Texto` | 05 Títulos dinámicos | Etiqueta "▲ 38.2% vs mismo período año anterior" |
| `Color Crecimiento` | 05 Títulos dinámicos | Verde si sube, rosa si baja, gris si no aplica |
| `Total Anillo` | 05 Títulos dinámicos | Total en texto para el centro del anillo |

| Año | % Crecimiento Anual (viejo) | % Crecimiento Comparable |
|---|---|---|
| 2023 | +117.1 % | +56.6 % |
| 2024 | +38.2 % | +38.2 % |
| 2025 | −54.2 % | +74.1 % |

### 📁 05 Títulos dinámicos
```DAX
Título Ventas =
"Ventas " & IF ( HASONEVALUE ( DimDate[CalendarYear] ),
    VALUES ( DimDate[CalendarYear] ), "todos los años" )
```
Uso: en el título de un visual → botón **fx** → *Valor del campo* → `Título Ventas`.

### Resultado de referencia (por año)

| Año | Ventas Totales | % Margen | Órdenes | Ticket Prom. | Clientes |
|---|---|---|---|---|---|
| 2022 | $14.6 M | 11.3 % | 1,692 | $8,606 | 1,207 |
| 2023 | $31.6 M | 2.9 % | 3,830 | $8,252 | 2,737 |
| 2024 | $43.7 M | 7.7 % | 14,244 | $3,066 | 10,591 |
| 2025 | $20.0 M | 17.1 % | 11,699 | $1,710 | 9,847 |

⚠️ **Años incompletos:** los datos van del **30/05/2022** al **29/06/2025** (revendedores hasta el 30/04/2025).
2022 y 2025 no son años completos, así que el `% Crecimiento Anual` de 2025 (−54 %) **no es una caída real**.
Para comparar años usá la tendencia mensual, o aclaralo en una nota en el reporte.

---

## 4. Páginas

Las páginas comparten **banner**, **filtros** y **navegador**. En el PBIR de trabajo, Año y Producto tienen grupos
sincronizados; la sincronización de Región y País requiere comprobación en Desktop.

### Página 1 — Resumen
*¿Cómo vamos en general?*

| Zona | Visual | Contenido |
|---|---|---|
| KPI 1 | Tarjeta | `Ventas Totales` (+ `% Crecimiento Anual` como etiqueta de referencia) |
| KPI 2 | Tarjeta | `Margen Bruto` (+ `% Margen Bruto`) |
| KPI 3 | Tarjeta | `Órdenes` |
| KPI 4 | Tarjeta | `Ticket Promedio` |
| KPI 5 | Tarjeta | `Clientes` |
| KPI 6 | Tarjeta | `% Ventas Internet` |
| Tendencia | Gráfico de líneas | Eje X: `CalendarYear` + `SpanishMonthName` (jerarquía) · Y: `Ventas Internet`, `Ventas Revendedores` |
| Canal | Gráfico de anillo | `Ventas Internet` vs `Ventas Revendedores` |
| Región | Barras | `SalesTerritoryGroup` · `Ventas Totales` |

### Página 2 — Productos
*¿Qué se vende y qué deja margen?*

| Visual | Contenido |
|---|---|
| KPI (4) | `Ventas Totales`, `Unidades Vendidas`, `% Margen Bruto`, `Precio Promedio` |
| Columnas agrupadas | Categoría · `Ventas Totales`; tooltips `% Margen Bruto` y `Unidades Vendidas`. El eje PBIR no incluye subcategoría. |
| Barras (Top 10) | `DimProduct[EnglishProductName]` · `Ventas Totales` · Top 10 por ventas |
| Dispersión | X `Ventas Totales`, Y `% Margen Bruto`, detalle subcategoría, tamaño `Unidades Vendidas` |
| Matriz | Categoría / Subcategoría × `CalendarYear` · `Ventas Totales`, `% Margen Bruto`; margen con formato condicional |

La columna agrupada reemplaza al Treemap por decisión de diseño. Productos fue revisada visualmente en Desktop;
revisar los filtros heredados. No se verificaron barras de datos en la matriz ni se documentaron líneas promedio.

### Página 3 — Mercados ✅
*¿Dónde vendemos?*

| Visual | Contenido |
|---|---|
| Mapa | `SalesTerritoryCountry` · tamaño `Ventas Totales` |
| Barras apiladas | `SalesTerritoryRegion` · `Ventas Internet` + `Ventas Revendedores` |
| Tabla | País, `Ventas Totales`, `% Margen Bruto`, `Clientes`, `Revendedores Activos` |

### Página 4 — Canales
*¿Internet o revendedores?*

| Visual | Contenido |
|---|---|
| KPI (8) | Internet: `Ventas Internet`, `Ticket Internet`, `Clientes`, `Ventas por Cliente`; Revendedores: `Ventas Revendedores`, `Ticket Revendedores`, `Revendedores Activos`, `Ventas por Revendedor` |
| Área apilada 100 % | Año / mes · `Ventas Internet` y `Ventas Revendedores` |
| Barras | `DimReseller[BusinessType]` · `Ventas Revendedores` |
| Top 10 empleados | `DimEmployee[FirstName]`, `LastName` · `Ventas Revendedores` |
| Tabla Top 15 revendedores | `ResellerName`, `BusinessType`, `Ventas Revendedores`, `Órdenes Revendedores`, `% Margen Revendedores` |

Incluye segmentadores de `BusinessType` y `EnglishPromotionType`. Quedan pendientes de comprobar en Desktop las interacciones
de BusinessType/Empleado con Internet, el efecto de Promoción sobre ambos canales y filtros heredados detectados en los visuales
de BusinessType y empleados. El área 100 % muestra participación, no importes; anotar que los datos de 2022 y 2025 son parciales.

### Página 5 — Clientes (Internet) ✅
*¿Quiénes compran por Internet?* (Exclusiva de `FactInternetSales` + `DimCustomer`, color `#7B2FF7`).

| Visual | Contenido |
|---|---|
| Filtros propios | `Gender`, `MaritalStatus`, `HouseOwnerFlag` |
| Tarjetas | `Ventas Internet`, `Clientes`, `Ticket Internet`, `Ventas por Cliente` |
| Columnas (principal) | `EnglishOccupation` · `Ventas Internet` |
| Barras horizontales | `EnglishEducation` · `Ventas Internet` |
| Barras horizontales | `CommuteDistance` (o `YearlyIncome`) · `Ventas Internet` |
| Matriz | `EnglishOccupation` → `EnglishEducation` × `Gender` · `Clientes`, `Ventas Internet`, `Ticket Internet` |

### Página 6 — Detalle
Matriz de filas Categoría → Subcategoría → Producto, columnas `CalendarYear` y valores `Ventas Totales`, `Unidades Vendidas`
y `% Margen Bruto`. El período incluye el campo `Trimestre` en el segmentador existente. PBIR configura subtotales y formato
condicional del margen; barras de datos, total general, legibilidad y drillthrough requieren validación en Desktop. La definición
revisada no declara campos de drillthrough.

---

## 5. Detalles que lo hacen épico

1. **Navegador de páginas ✅:** ya configurado en el banner superior con todas las pestañas.
2. **Sincronizar filtros:** revisar en Vista → *Sincronizar segmentaciones*. La sincronización de Región y País está pendiente de validación.
3. **Botón "Limpiar filtros":** Insertar → Botones → *Borrar todas las segmentaciones*.
4. **Formato condicional:** usar barras de datos en `Ventas Totales` y color de fondo en `% Margen Bruto` solo donde esté configurado y comprobado; la matriz de Detalle aún requiere revisión visual.
5. **Información sobre herramientas (tooltip):** crear una página chica (Configuración del lienzo → *Información sobre herramientas*) con 3 tarjetas, y asignarla a los gráficos. Al pasar el mouse muestra el detalle.
6. **Obtener detalles (drillthrough):** la página Detalle no declara campos de drillthrough en PBIR. Configurarlo y probarlo en Desktop antes de documentarlo como disponible.
7. **Títulos dinámicos:** con la medida `Título Ventas`, el título cambia según el año elegido.
8. **Consistencia:** mismo tamaño de tarjetas, mismas márgenes (16 px), máximo 2 colores fuertes por gráfico.

---

## Checklist

- [ ] 1.1 Fecha automática desactivada
- [ ] 1.2 `DimDate` marcada como tabla de fechas
- [x] 1.3 Relaciones de fecha por `OrderDateKey`
- [ ] 1.4 Relaciones de territorio y revendedor
- [ ] 1.5 Claves ocultas, meses ordenados, años sin resumir
- [ ] 2 Tabla `_Medidas` creada
- [ ] 3 Medidas creadas con formato y carpeta
- [x] 4 Páginas presentes en el PBIP: Resumen · Productos · Mercados · Canales · Clientes · Detalle (tres implementadas; validación visual pendiente donde se indica)
- [ ] 5 Navegador, filtros sincronizados, formato condicional, tooltips
