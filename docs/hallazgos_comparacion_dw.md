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
| DimProduct | 606 | 606 | 0 | ✅ Igual (SCD Tipo 2, sección 8) |
| DimEmployee | 296 | 296 | 0 | ✅ Igual (SCD Tipo 2 + `ParentEmployeeKey`, secciones 8 y 13) |
| DimSalesTerritory | 11 | 11 | 0 | ✅ Igual (incluye fila `"NA"`, sección 9) |
| DimGeography | 655 | 655 | 0 | ✅ Igual (filtrada a clientes y revendedores, sección 10) |
| DimDate | 1.461 | 3.652 | -2.191 | ✅ Justificada por rango OLTP 2022–2025 (sección 3) |

### Totales de medidas

| Medida | Internet ETL | Internet oficial | Reseller ETL | Reseller oficial |
|---|---:|---:|---:|---:|
| OrderQuantity | 60.398 | 60.398 | 214.516 | 214.378 |
| SalesAmount | 29.358.677,22 | 29.358.677,22 | 80.487.704,20 | 80.450.596,98 |
| DiscountAmount | 0,00 | 0,00 | 527.507,91 | 527.507,93 |
| TaxAmt | 2.348.694,23 | 2.348.694,23 | 7.838.280,23 | 6.436.047,61 |
| Freight | 733.968,90 | 733.969,61 | 2.449.462,58 | 2.011.265,92 |
| TotalProductCost | 17.277.793,58 | 17.277.793,58 | 80.010.807,23 | 79.980.114,38 |

En `FactInternetSales`, **`OrderQuantity`, `SalesAmount`, `DiscountAmount`, `TaxAmt` y `TotalProductCost` coinciden al centavo** (0,00 de diferencia). En `FactResellerSales`, las diferencias de `OrderQuantity`, `SalesAmount` y `TotalProductCost` corresponden exactamente a las 64 líneas reales que el DW oficial descarta (sección 5), y las de `TaxAmt` y `Freight` al prorrateo fiel de la cabecera (sección 6).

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
| **ETL** | Prorrateo del valor real de la cabecera: `TaxAmt = TaxAmt_orden × (SalesAmount / SubTotal)`, y lo mismo para `Freight` ([ETL/transform/helpers.py](../ETL/transform/helpers.py), función `_prepare_fact_measures`). |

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

**Qué se encontró inicialmente:** `ProductStandardCost` difería en 2.449 líneas de `FactInternetSales` cuando el ETL tomaba únicamente el costo actual (`Production.Product.StandardCost`), elevando `TotalProductCost` a 17,67 M contra 17,28 M del oficial.

**Resolución aplicada en el ETL actual:** se implementó SCD Tipo 2 en `DimProduct` alimentado desde `Production.ProductCostHistory` y `Production.ProductListPriceHistory` del OLTP ([ETL/transform/shared_dims.py](../ETL/transform/shared_dims.py)), cruzando cada línea de venta con el `StandardCost` vigente en `OrderDate` mediante `_resolve_scd2_lookup()`. Así el costo histórico proviene fielmente del OLTP sin heredar las fechas corruptas del DW oficial (sección 5).

---

## 8. Hallazgo: historia de cambios (SCD tipo 2) en DimProduct y DimEmployee

**Qué se encontró inicialmente:** el DW oficial guarda varias versiones históricas de productos y empleados:

| Dimensión | Entidades distintas | Filas en el oficial | Filas en ETL inicial |
|---|---:|---:|---:|
| DimProduct | 504 | 606 | 504 |
| DimEmployee | 290 | 296 | 290 |

**Resolución aplicada en el ETL actual:** ambas dimensiones ahora implementan **SCD Tipo 2** derivado directamente de las tablas históricas del OLTP:
- **DimProduct:** combina `Production.ProductCostHistory` y `Production.ProductListPriceHistory` con `StartDate`, `EndDate` y `Status`, resolviendo la versión vigente en `OrderDate` para cada hecho.
- **DimEmployee:** usa `HumanResources.EmployeeDepartmentHistory` + `HumanResources.Department` con `StartDate`, `EndDate` y `Status`, además de la jerarquía recursiva `ParentEmployeeKey` derivada de `OrganizationNode`.

---

## 9. Hallazgo: fila "NA" en DimSalesTerritory

El DW oficial incluye una fila adicional (`SalesTerritoryKey = 11`, `SalesTerritoryAlternateKey = 0`, `SalesTerritoryRegion = 'NA'`) como registro convencional de territorio desconocido.

**Resolución aplicada en el ETL actual:** se agregó dicha fila convencional en `build_shared_dimensions()` ([ETL/transform/shared_dims.py](../ETL/transform/shared_dims.py)) para empatar las 11 filas del DW oficial.

---

## 10. Hallazgo: DimGeography con 28 filas adicionales

**Qué se encontró inicialmente:** el ETL generaba 683 ubicaciones frente a 655 del oficial porque construía `DimGeography` sobre todas las filas de `Person.Address` (incluyendo direcciones exclusivas de proveedores y empleados).

**Resolución aplicada en el ETL actual:** `DimGeography` ahora se filtra exclusivamente a las direcciones asociadas a clientes B2C (`PersonID`) y tiendas revendedoras B2B (`StoreID`) en `Person.BusinessEntityAddress` (más `BillToAddressID` de órdenes), eliminando ubicaciones ajenas a los datamarts de ventas.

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

## 13. Columnas incorporadas y columnas omitidas deliberadamente

En la versión actual del ETL se incorporaron las columnas analíticas más relevantes que faltaban inicialmente:
- **`DimCustomer`:** 12 atributos demográficos parseados del XML `Person.Person.Demographics` (`BirthDate`, `MaritalStatus`, `Gender`, `YearlyIncome`, `TotalChildren`, `NumberChildrenAtHome`, `EnglishEducation`, `EnglishOccupation`, `HouseOwnerFlag`, `NumberCarsOwned`, `DateFirstPurchase`, `CommuteDistance`).
- **`DimReseller`:** `NumberEmployees` (desde `Sales.Store.Demographics`), `FirstOrderYear` y `LastOrderYear`.
- **`DimEmployee`:** `ParentEmployeeKey` (llave foránea recursiva de jerarquía organizacional, única llave que faltaba frente al DW oficial).

Las columnas restantes del DW oficial que se omiten de forma deliberada corresponden a traducciones en múltiples idiomas (francés, chino, árabe, hebreo, etc.), imágenes binarias (`LargePhoto`, `EmployeePhoto`, `SalesTerritoryImage`), campos sintéticos (`IpAddressLocator`) y fechas redundantes en las tablas de hechos.

---

## 14. Estado del script `sql/compare_with_dw.sql`

| Sección | Qué compara | Observación |
|---|---|---|
| 1 | Filas por tabla | Válida |
| 2 | Totales de medidas | Válida |
| 3 y 4 | Ventas por año | **No es comparable directamente.** Por el desplazamiento de fechas (sección 3), los años del ETL (2022–2025) no se cruzan con los del oficial (2010–2014). |
| 5 | Líneas de Reseller que el oficial excluye | **Corregida.** Ahora compara por `SalesOrderNumber` + `SalesOrderLineNumber`, detectando tanto las 10 órdenes ausentes por completo como las 13 parciales (64 líneas en total). |
| 6 | Ventas por categoría (Internet Sales) | Válida |
