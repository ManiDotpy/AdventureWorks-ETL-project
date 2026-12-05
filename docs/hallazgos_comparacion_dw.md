# Hallazgos: comparación entre el DW del ETL y el DW oficial de Microsoft

Este documento resume las diferencias encontradas entre `AdventureWorks_Datamarts` (la bodega generada por nuestro ETL) y `AdventureWorksDW2025` (la bodega oficial de Microsoft), y justifica por qué el resultado no es idéntico.

**Alcance:** los dos datamarts del proyecto, *Internet Sales* y *Reseller Sales*. Son 13 tablas: 2 tablas de hechos, 8 dimensiones y 3 dimensiones de jerarquía (copo de nieve).

---

## 1. Cómo se hizo la comparación

- Las tres bases de datos se ejecutan en el mismo contenedor de SQL Server 2025 (ver `docker/README.md`):
  - `AdventureWorks2025`: OLTP de origen.
  - `AdventureWorksDW2025`: DW oficial, usado como referencia.
  - `AdventureWorks_Datamarts`: DW generado por el ETL.
- Se ejecutó el ETL completo (`python main.py`) contra el OLTP y se cargaron las 13 tablas.
- Se cruzaron las dos bodegas mediante consultas SQL entre bases de datos:
  - **Hechos:** se compararon por llave natural (`SalesOrderNumber` + `SalesOrderLineNumber`).
  - **Dimensiones:** se compararon por llave alterna.

---

## 2. Resumen

### Filas por tabla

| Tabla | ETL | Oficial | Diferencia | Estado |
|---|---:|---:|---:|---|
| FactInternetSales | 60.398 | 60.398 | 0 | ✅ Igual |
| FactResellerSales | 60.919 | 60.855 | +64 | ✅ Justificada (sección 5) |
| DimCustomer | 18.484 | 18.484 | 0 | ✅ Igual |
| DimReseller | 701 | 701 | 0 | ✅ Igual |
| DimCurrency | 105 | 105 | 0 | ✅ Igual |
| DimPromotion | 16 | 16 | 0 | ✅ Igual |
| DimProductCategory | 4 | 4 | 0 | ✅ Igual |
| DimProductSubcategory | 37 | 37 | 0 | ✅ Igual |
| DimProduct | 504 | 606 | -102 | ⚠️ Sin historia SCD (sección 8) |
| DimEmployee | 290 | 296 | -6 | ⚠️ Sin historia SCD (sección 8) |
| DimSalesTerritory | 10 | 11 | -1 | ⚠️ Falta la fila "NA" (sección 9) |
| DimGeography | 683 | 655 | +28 | ❓ Pendiente de análisis (sección 10) |
| DimDate | 1.461 | 3.652 | -2.191 | ✅ Justificada (sección 3) |

### Totales de medidas

| Medida | Internet ETL | Internet oficial | Reseller ETL | Reseller oficial |
|---|---:|---:|---:|---:|
| OrderQuantity | 60.398 | 60.398 | 214.516 | 214.378 |
| SalesAmount | 29.358.677,22 | 29.358.677,22 | 80.487.704,20 | 80.450.596,98 |
| DiscountAmount | 0,00 | 0,00 | 527.507,91 | 527.507,93 |
| TaxAmt | 2.348.694,23 | 2.348.694,23 | 7.838.280,23 | 6.436.047,61 |
| Freight | 733.968,90 | 733.969,61 | 2.449.462,58 | 2.011.265,92 |
| TotalProductCost | 17.670.734,34 | 17.277.793,58 | 82.803.743,43 | 79.980.114,38 |

En Reseller, las diferencias de `OrderQuantity` y `SalesAmount` corresponden exactamente a las 64 líneas adicionales (sección 5).

---

## 3. Hallazgo: fechas desplazadas 4.170 días

**Qué se encontró:** en la versión 2025 del OLTP, Microsoft desplazó todas las fechas de las órdenes, pero no hizo lo mismo en el DW. Para todas las órdenes, la diferencia es exactamente de **4.170 días**.

| | Rango de `OrderDate` |
|---|---|
| OLTP `AdventureWorks2025` | 2022-05-30 a 2025-06-29 |
| DW oficial `AdventureWorksDW2025` | 2010-12-29 a 2013-11-29 |

Por ejemplo, la orden `SO43659` tiene fecha 2022-05-30 en el OLTP y 2010-12-29 en el DW oficial.

**Consecuencias:**
- Todas las `OrderDateKey`, `DueDateKey` y `ShipDateKey` difieren entre ambas bodegas.
- `DimDate` cubre rangos distintos. El oficial abarca un calendario fijo de 10 años, de 2005 a 2014. El ETL genera los años completos que cubren las ventas del OLTP, de 2022 a 2025.

**Decisión: se mantiene el calendario del OLTP.** El ETL debe reflejar la fuente de la que extrae. Aplicar un desplazamiento artificial de 4.170 días solo para imitar el DW oficial haría que las fechas de la bodega no correspondieran con las transacciones reales del sistema de origen.

---

## 4. Hallazgo: el OLTP y el DW contienen los mismos datos

Más allá del desplazamiento de fechas, el contenido de las ventas es el mismo:

- **FactInternetSales:** las 60.398 líneas existen en ambas bodegas.
- **FactResellerSales:** las 60.855 líneas comunes coinciden en `SalesAmount` y `OrderQuantity`, sin ninguna diferencia.
- **Ventas por categoría de producto (Internet Sales):** coinciden al centavo.

| Categoría | Líneas | Ventas |
|---|---:|---:|
| Bikes | 15.205 | 28.318.144,65 |
| Accessories | 36.092 | 700.759,96 |
| Clothing | 9.101 | 339.772,61 |

Esto confirma que el DW oficial es una referencia válida, aunque esté desfasado en fechas.

---

## 5. Hallazgo: 64 líneas de Reseller Sales que el DW oficial descarta

**Qué se encontró:**
- El ETL carga 64 líneas que no existen en el DW oficial.
- Pertenecen a 23 órdenes, casi todas del vendedor con `BusinessEntityID` 288.
- 10 de esas órdenes faltan por completo en el oficial; las otras 13 están solo en parte.
- En total suman 138 unidades y 37.107 en `SalesAmount`.

**Causa:** la dimensión `DimProduct` del DW oficial tiene **rangos de vigencia inválidos**.
- **200 de sus 606 versiones** tienen `EndDate` anterior a `StartDate`, lo que afecta a 157 productos. Por ejemplo:

  | ProductAlternateKey | StartDate | EndDate |
  |---|---|---|
  | TG-W091-L | 2012-07-01 | 2008-12-27 |
  | BK-R93R-62 | 2011-07-01 | 2007-12-28 |

- Al cargar los hechos, el DW oficial busca la versión del producto vigente en la fecha de la orden. Para estas 64 líneas no existe ninguna versión válida, así que la línea se descarta.
  - Ninguno de los productos involucrados tiene una versión vigente en la fecha de la orden.
  - Todos los productos sí existen en `DimProduct`.
- Se descartó que la causa fuera el empleado: el vendedor 288 (Rachel Valdez) existe en `DimEmployee` con vigencia desde 2012-12-28, que es la fecha de la primera de esas órdenes.

**Decisión: se mantienen las 64 líneas.** Son ventas reales registradas en el OLTP. Su ausencia en el DW oficial se debe a un defecto de datos de Microsoft, probablemente un desplazamiento de fechas aplicado a `StartDate` pero no a `EndDate`. Excluirlas haría que el ETL subreportara ventas.

---

## 6. Hallazgo: cálculo de impuestos y flete por línea

En el OLTP, el impuesto (`TaxAmt`) y el flete (`Freight`) se registran **por orden**, en `Sales.SalesOrderHeader`. Las tablas de hechos tienen granularidad **por línea**, de modo que es necesario repartirlos entre las líneas. Cada bodega lo hace de forma distinta:

| | Regla |
|---|---|
| **DW oficial** | Porcentaje fijo sobre la línea: `TaxAmt = SalesAmount × 8%` y `Freight = SalesAmount × 2,5%`. Se verificó que se cumple en el 100% de las filas de ambos hechos. |
| **ETL** | Prorrateo del valor real de la cabecera: `TaxAmt = TaxAmt_orden × (SalesAmount / SubTotal)`, y lo mismo para `Freight` ([ETL/transform.py](../ETL/transform.py), función `_prepare_fact_measures`). |

**Ejemplo con la orden `SO43659`:**
- Cabecera en el OLTP: `SubTotal` = 20.565,62, `TaxAmt` = 1.971,51 (9,59%) y `Freight` = 616,10.
- Resultado por línea:

  | Línea | SalesAmount | TaxAmt oficial | TaxAmt ETL | Freight oficial | Freight ETL |
  |---|---:|---:|---:|---:|---:|
  | 1 | 2.024,99 | 162,00 | 194,13 | 50,62 | 60,66 |
  | 2 | 6.074,98 | 486,00 | 582,38 | 151,87 | 181,99 |

**Por qué coincide en Internet Sales y no en Reseller Sales:**
- En las ventas por Internet, el OLTP ya registra el impuesto en exactamente 8% y el flete en 2,5% del subtotal, así que ambas reglas producen el mismo resultado. La diferencia de 0,71 en el flete total es redondeo.
- En las ventas a revendedores, el impuesto real varía por orden y las reglas se separan: 7,84 M en el ETL contra 6,44 M en el oficial.

**Decisión: se mantiene el prorrateo del ETL.** Es fiel al sistema de origen: la suma de las líneas de una orden reproduce exactamente el impuesto y el flete que se cobraron. La regla del oficial es una simplificación que produce montos que nunca existieron en el OLTP.

---

## 7. Hallazgo: costo estándar del producto

**Qué se encontró:** `ProductStandardCost` difiere en 2.449 líneas de FactInternetSales. Por eso `TotalProductCost` es mayor en el ETL: 17,67 M contra 17,28 M.

**Causa probable:**
- El DW oficial toma el costo de la versión del producto vigente en la fecha de la orden, a través de la historia de `DimProduct`.
- El ETL usa el costo estándar actual del producto (`Production.Product.StandardCost`).

Esta causa no se verificó línea por línea. Además, como el 33% de las versiones de `DimProduct` oficial tienen rangos de fecha inválidos (sección 5), el costo histórico del oficial no es una referencia confiable.

**Decisión:** se mantiene el costo actual. Si en el futuro se implementa la historia de productos (sección 8), el costo histórico debe construirse desde `Production.ProductCostHistory` del OLTP, no copiarse del DW oficial.

---

## 8. Hallazgo: historia de cambios (SCD tipo 2) en DimProduct y DimEmployee

**Qué se encontró:** el DW oficial guarda varias versiones de algunos productos y empleados.

| Dimensión | Entidades distintas | Filas en el oficial | Filas en el ETL |
|---|---:|---:|---:|
| DimProduct | 504 | 606 | 504 |
| DimEmployee | 290 | 296 | 290 |

En DimEmployee, 5 empleados tienen 2 o 3 versiones.

**Decisión: el ETL mantiene una fila por entidad.** La historia de productos del oficial tiene rangos de vigencia inválidos (sección 5), así que replicarla tal cual introduciría el mismo defecto. Si se decide implementar SCD tipo 2, debe derivarse de las tablas históricas del OLTP:
- Para productos: `Production.ProductCostHistory` y `Production.ProductListPriceHistory`.
- Para empleados: `HumanResources.EmployeeDepartmentHistory`.

---

## 9. Hallazgo: fila "NA" en DimSalesTerritory

El DW oficial incluye una fila adicional que no existe en el OLTP:

| SalesTerritoryKey | SalesTerritoryAlternateKey | SalesTerritoryRegion |
|---:|---:|---|
| 11 | 0 | NA |

Es un registro convencional de "territorio desconocido" o "no aplica". El ETL no la genera porque ninguna venta del OLTP la necesita. **Estado:** diferencia menor, que se puede agregar si se busca igualdad exacta de filas.

---

## 10. Hallazgo: DimGeography con 28 filas adicionales

El ETL genera 683 ubicaciones y el oficial 655. **Estado: pendiente de análisis.** Todavía no se identificó si la diferencia se debe al criterio de unicidad (ciudad, estado y código postal) o a las direcciones que se incluyen.

---

## 11. Hallazgo: llaves sustitutas con numeración distinta

Algunas dimensiones numeran sus llaves de forma distinta en cada bodega, aunque representan las mismas entidades.

| Llave | ¿Coincide? | Ejemplo |
|---|---|---|
| CustomerKey | ✅ 100% | |
| PromotionKey | ✅ 100% | |
| SalesTerritoryKey | ✅ 100% | |
| ProductKey | ❌ 0% | El oficial usa 310 donde el ETL usa 749 |
| CurrencyKey | ❌ 0% | USD es 100 en el oficial y 99 en el ETL |

**Decisión: no se igualan.** Las llaves sustitutas son identificadores internos de la bodega, sin significado de negocio. Cualquier análisis da el mismo resultado sin importar su numeración. Las comparaciones con el oficial deben hacerse por llave natural o alterna (`ProductAlternateKey`, `CurrencyAlternateKey`).

---

## 12. Hallazgo: diferencias de tipo de datos

| Columna | Oficial | ETL |
|---|---|---|
| `FactInternetSales.SalesOrderLineNumber` | `tinyint` | `smallint` |
| `FactResellerSales.SalesOrderLineNumber` | `tinyint` | `smallint` |
| `DimReseller.BusinessType` | `varchar` | `nvarchar` |

Las diferencias son menores y no afectan los resultados.

---

## 13. Columnas faltantes (pendiente)

Las 13 tablas del ETL tienen los mismos nombres que en el DW oficial, y sus columnas son un subconjunto de las oficiales. Faltan 92 columnas:
- Solo una es llave: `DimEmployee.ParentEmployeeKey`, que referencia a la propia `DimEmployee`.
- El resto son atributos descriptivos: datos demográficos de cliente y revendedor, traducciones, imágenes y fechas.

Su incorporación se evaluará más adelante.

---

## 14. Limitaciones del script `sql/compare_with_dw.sql`

| Sección | Qué compara | Observación |
|---|---|---|
| 1 | Filas por tabla | Válida |
| 2 | Totales de medidas | Válida |
| 3 y 4 | Ventas por año | **No es comparable.** Por el desplazamiento de fechas (sección 3), los años del ETL (2022–2025) no se cruzan con los del oficial (2010–2014). |
| 5 | Órdenes de Reseller que el oficial excluye | **Incompleta.** Solo detecta las 10 órdenes ausentes por completo, no las 13 parciales: ve 10 de las 64 líneas. Debería comparar por `SalesOrderNumber` + `SalesOrderLineNumber`. |
| 6 | Ventas por categoría (Internet Sales) | Válida |

Además, el encabezado del script menciona `localhost\SQLEXPRESS`; con Docker el servidor es `localhost,1433`.
