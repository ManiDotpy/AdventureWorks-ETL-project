# Guía del dashboard de ventas (Power BI)

Guía paso a paso para construir el reporte sobre el data mart AdventureWorks.
Todas las medidas DAX de esta guía fueron probadas contra el modelo de `visualization.pbix`.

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

Todas las páginas comparten: **banner** (grupo copiado) + **barra de filtros** (sincronizada) + **navegador de páginas**.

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
| Tarjetas | `Unidades Vendidas`, `% Margen Bruto`, `Ticket Promedio` |
| Árbol jerárquico (Treemap) | `EnglishProductCategoryName` → `EnglishProductSubcategoryName` · `Ventas Totales` |
| Barras (Top 10) | `EnglishProductName` · `Ventas Totales` · Filtro *N superior* = 10 |
| Dispersión | Eje X `Ventas Totales`, eje Y `% Margen Bruto`, detalle `EnglishProductSubcategoryName` |
| Matriz | Categoría / Subcategoría × `CalendarYear` · `Ventas Totales` con formato condicional |

### Página 3 — Mercados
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
| Tarjetas | `Ventas Internet`, `Ventas Revendedores`, `Clientes`, `Revendedores Activos` |
| Columnas agrupadas | `CalendarYear` · ambos canales |
| Top 10 revendedores | `ResellerName` · `Ventas Revendedores` |
| Por tipo de negocio | `BusinessType` · `Ventas Revendedores` |
| Top vendedores | `DimEmployee[FirstName]` + `LastName` · `Ventas Revendedores` |

### Página 5 — Clientes (Internet)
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
Una **matriz** grande: filas Categoría → Subcategoría → Producto, columnas `CalendarYear`,
valores `Ventas Totales`, `Unidades Vendidas`, `% Margen Bruto`. Para quien necesita los números exactos.

---

## 5. Detalles que lo hacen épico

1. **Navegador de páginas:** Insertar → Botones → Navegador → *Navegador de páginas*. Ponelo en el banner, a la derecha.
2. **Sincronizar filtros:** Vista → *Sincronizar segmentaciones* → tildar todas las páginas.
3. **Botón "Limpiar filtros":** Insertar → Botones → *Borrar todas las segmentaciones*.
4. **Formato condicional:** en matrices y tablas, *Formato condicional → Barras de datos* sobre `Ventas Totales`, y *Color de fondo* en `% Margen Bruto` (verde alto / rosa bajo).
5. **Información sobre herramientas (tooltip):** crear una página chica (Configuración del lienzo → *Información sobre herramientas*) con 3 tarjetas, y asignarla a los gráficos. Al pasar el mouse muestra el detalle.
6. **Obtener detalles (drillthrough):** en la página Productos, arrastrar `EnglishProductCategoryName` a *Obtener detalles*. Desde cualquier gráfico, clic derecho en una categoría → te lleva filtrado.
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
- [ ] 4 Páginas: Resumen · Productos · Mercados · Canales · Detalle
- [ ] 5 Navegador, filtros sincronizados, formato condicional, tooltips
