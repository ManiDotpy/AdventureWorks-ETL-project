# Guía de Preparación para Sustentación Individual — AdventureWorks ETL

Esta guía reúne las preguntas más probables (conceptuales, de código, de diseño, de validación y "preguntas trampa" en vivo) que puede hacer el profesor durante la sustentación individual, con respuestas directas basadas exactamente en tu proyecto.

> [!TIP]
> **Cifras clave para tener claras en la cabeza:**
> * **13 tablas totales en destino:** 11 dimensiones (8 compartidas + 3 exclusivas) y 2 tablas de hechos.
> * **Empate exacto con Microsoft:** **10 de las 13 tablas tienen `0` filas de diferencia** frente a `AdventureWorksDW2025` (incluyendo `DimProduct = 606`, `DimEmployee = 296`, `DimGeography = 655`, `DimCustomer = 18,484`, `DimReseller = 701` y `FactInternetSales = 60,398`; `DimSalesTerritory` mantiene los `10` territorios reales del OLTP sin la fila sintética `'NA'`).
> * **Granularidad:** 1 fila por línea de producto dentro de un pedido (`SalesOrderNumber` + `SalesOrderLineNumber`).
> * **Volumen exacto migrado:** `60,398` líneas (*Internet Sales*) + `60,919` líneas (*Reseller Sales*) = **`121,317` líneas** (100% de `Sales.SalesOrderDetail`, **0 pérdidas y 0 duplicados**).
> * **Ventas totales:** **\$29,358,677.22** (*Internet*) + **\$80,487,704.20** (*Reseller*) = **\$109,846,381.42**.

---

## Mapa Visual del Flujo y Modelo Dimensional

```mermaid
flowchart LR
    subgraph OLTP["Origen: AdventureWorks2025 (OLTP)"]
        S["Esquema Sales (Pedidos, Clientes, Tiendas XML, Monedas, Territorios)"]
        P["Esquema Production (Productos, Historial Costos/Precios, Categorías)"]
        PE["Esquema Person (Personas XML, Correos, Direcciones, Países)"]
        HR["Esquema HumanResources (Empleados, OrganizationNode, Historial Deptos)"]
    end

    subgraph ETL["Pipeline Python (main.py)"]
        E["1. Extract (ETL/extract.py)"]
        T["2. Transform (ETL/transform/: shared_dims, internet_sales, reseller_sales, helpers)"]
        L["3. Load (ETL/load.py)"]
        E --> T --> L
    end

    subgraph DW["Destino: AdventureWorks_Datamarts (Constelación + Copo de Nieve)"]
        SD["8 Dimensiones Conformadas (DimDate, DimProduct SCD2, DimProductSubcategory, DimProductCategory, DimGeography, DimSalesTerritory, DimPromotion, DimCurrency)"]
        FI["Datamart 1: DimCustomer (Demografía XML) + FactInternetSales (OnlineOrderFlag = 1)"]
        FR["Datamart 2: DimReseller + DimEmployee (SCD2 + ParentEmployeeKey) + FactResellerSales (OnlineOrderFlag = 0)"]
        SD --> FI
        SD --> FR
    end

    OLTP --> E
    L --> DW
```

---

## Bloque 1: Propósito del ETL y Diseño del Modelo Dimensional

### 1. ¿Cuál es el objetivo del ETL? ¿Por qué no hacer las consultas directamente sobre `AdventureWorks2025`?
* **Respuesta:** La base operacional (`AdventureWorks2025`) es un sistema **OLTP** diseñado para registrar transacciones rápidas del día a día, altamente normalizado (71 tablas en 6 esquemas), donde las ventas online y de revendedores están mezcladas, no existe tabla calendario (`DimDate`), y datos clave como la demografía de clientes y sucursales viven dentro de columnas **XML**. El ETL integra, limpia y reestructura esos datos en un modelo **OLAP dimensional** (`AdventureWorks_Datamarts`) optimizado para consultas analíticas rápidas y visualización en Power BI.

### 2. ¿Qué tipo de esquema dimensional implementaron: Estrella, Copo de Nieve o Constelación?
* **Respuesta:** Es una combinación de **Constelación de Hechos** (*Fact Constellation*) y **Copo de Nieve** (*Snowflake*):
  * **Constelación de Hechos:** existen **2 tablas de hechos** (`FactInternetSales` y `FactResellerSales`) que comparten **8 dimensiones conformadas**.
  * **Copo de Nieve:** se normalizan explícitamente dos jerarquías:
    1. `DimProduct` → `DimProductSubcategory` → `DimProductCategory`
    2. `DimCustomer` / `DimReseller` → `DimGeography` → `DimSalesTerritory`

### 3. ¿Cuál es la granularidad de las tablas de hechos y cómo se garantiza en el código?
* **Respuesta:** La granularidad es **una línea de producto dentro de una orden de venta**, identificada por la llave primaria compuesta `(SalesOrderNumber, SalesOrderLineNumber)` definida en [sql/create_datamarts.sql](../sql/create_datamarts.sql) (siendo `SalesOrderNumber` una **dimensión degenerada**). En `_prepare_fact_measures()` ([ETL/transform/helpers.py](../ETL/transform/helpers.py)) ordenamos por `["SalesOrderID", "SalesOrderDetailID"]` y generamos el consecutivo `1, 2, 3...` por pedido usando `df.groupby("SalesOrderID").cumcount() + 1`.

### 4. ¿Qué diferencia hay entre dimensiones conformadas y dimensiones exclusivas?
* **Respuesta:**
  * **Conformadas (compartidas por ambos datamarts — 8 tablas):** `DimDate`, `DimCurrency`, `DimPromotion`, `DimSalesTerritory`, `DimProductCategory`, `DimProductSubcategory`, `DimProduct` y `DimGeography`. Se construyen una sola vez en `build_shared_dimensions()` ([ETL/transform/shared_dims.py](../ETL/transform/shared_dims.py)) para garantizar que ambos canales usen exactamente las mismas llaves y definiciones.
  * **Exclusivas:** `DimCustomer` participa solo en *Internet Sales* ([ETL/transform/internet_sales.py](../ETL/transform/internet_sales.py)); `DimReseller` (sucursales) y `DimEmployee` (vendedores B2B) participan solo en *Reseller Sales* ([ETL/transform/reseller_sales.py](../ETL/transform/reseller_sales.py)).

### 5. ¿Por qué `FactInternetSales` y `FactResellerSales` tienen 3 llaves hacia `DimDate` (`OrderDateKey`, `DueDateKey`, `ShipDateKey`)?
* **Respuesta:** Eso en modelado Kimball se llama ***Role-Playing Dimension*** (dimensión con múltiples roles). En lugar de duplicar 3 tablas de calendario en SQL Server, existe una sola `DimDate` física y cada tabla de hechos tiene 3 llaves foráneas hacia ella para analizar ventas por fecha de pedido, fecha de vencimiento o fecha de envío.

### 6. ¿Qué diferencia hay entre llave subrogada (`*Key`) y llave natural/alterna (`*AlternateKey`)?
* **Respuesta:** La **llave natural o alterna** viene del sistema operacional (por ejemplo `CurrencyCode = 'USD'`, `ProductNumber = 'BK-M68B-38'` o `NationalIDNumber` del empleado). La **llave subrogada** (`CurrencyKey`, `ProductKey`, `EmployeeKey`, `GeographyKey`) es un entero secuencial (`1, 2, 3...`) generado por el ETL. Optimiza `JOIN`s numéricos y es indispensable para soportar **SCD Tipo 2** (donde un mismo `ProductAlternateKey` aparece en varias filas con distinto `ProductKey`).

---

## Bloque 2: Preguntas sobre Extracción (`ETL/extract.py` y `main.py`)

### 7. ¿Por qué en `extract.py` escribieron las columnas explícitas en cada `SELECT` en lugar de hacer `SELECT *`?
* **Respuesta:** Por dos razones técnicas en [ETL/extract.py](../ETL/extract.py):
  1. **Compatibilidad ODBC:** tablas de AdventureWorks como `Person.Address` contienen tipos espaciales CLR (`SpatialLocation` de tipo `geography`) y `HumanResources.Employee` tiene `OrganizationNode` (`hierarchyid`), que lanzan error en `pyodbc` con `SELECT *`. Por eso omitimos `SpatialLocation` y convertimos `OrganizationNode` explícitamente a texto con `ISNULL(OrganizationNode.ToString(), '/') AS OrganizationPath`.
  2. **Eficiencia de memoria:** solo cargamos a RAM las columnas de las 24 tablas que realmente participan en las dimensiones o medidas.

### 8. ¿Cómo extrajeron los datos de los campos XML `Demographics` en clientes (`Person.Person`) y sucursales (`Sales.Store`)?
* **Respuesta:** En [ETL/extract.py](../ETL/extract.py) convertimos ambos XML a texto desde SQL Server con `CAST(Demographics AS NVARCHAR(MAX)) AS Demographics`, y en [ETL/transform/helpers.py](../ETL/transform/helpers.py) los parseamos con `xml.etree.ElementTree`:
  * `_parse_person_demographics()` extrae 12 atributos para `DimCustomer` (`BirthDate`, `MaritalStatus`, `Gender`, `YearlyIncome` mapeado a valor numérico `MONEY`, `TotalChildren`, `NumberChildrenAtHome`, `EnglishEducation`, `EnglishOccupation`, `HouseOwnerFlag`, `NumberCarsOwned`, `DateFirstPurchase`, `CommuteDistance`).
  * `_parse_store_demographics()` extrae 5 atributos para `DimReseller` (`BusinessType`, `NumberEmployees`, `AnnualSales`, `AnnualRevenue`, `YearOpened`).

### 9. ¿Qué pasa internamente cuando ejecutan `python main.py --datamart internet` en lugar de `python main.py`?
* **Respuesta:** `argparse` en [main.py](../main.py) pasa `datamart="internet"` a las 3 fases:
  * **Extract:** filtra desde SQL `WHERE OnlineOrderFlag = 1` en `SalesOrderHeader` y `SalesOrderDetail`, y omite las 5 consultas exclusivas de revendedores (`stores`, `employees`, `employee_dept_history`, `departments`, `sales_persons`).
  * **Transform:** [ETL/transform/\_\_init\_\_.py](../ETL/transform/__init__.py) ejecuta `build_shared_dimensions` + `build_internet_sales_datamart` (sin ejecutar `build_reseller_sales_datamart`).
  * **Load:** solo limpia y recarga `FactInternetSales` y `DimCustomer`, e inserta de forma incremental únicamente llaves faltantes en las dimensiones compartidas sin tocar `FactResellerSales`.

### 10. ¿Cómo manejan la configuración para que el código funcione en el PC de cualquier compañero sin conflictos en Git?
* **Respuesta:** En [main.py](../main.py) implementamos `load_env_file()`, que carga variables desde un archivo local `.env` (excluido en `.gitignore`) soportando tanto autenticación de Windows como autenticación SQL (Docker), mientras compartimos la plantilla [.env.example](../.env.example) y el script DDL [sql/create_datamarts.sql](../sql/create_datamarts.sql).

---

## Bloque 3: Preguntas sobre Transformación (`ETL/transform/`)

### 11. ¿Por qué modularizaron la transformación en una carpeta `ETL/transform/` en lugar de un solo archivo?
* **Respuesta:** Para separar claramente las responsabilidades sin superar ~400 líneas por archivo y evitar conflictos en Git, manteniendo intacto el contrato `from ETL.transform import transform_data` en [main.py](../main.py):
  * [\_\_init\_\_.py](../ETL/transform/__init__.py): orquestador (`transform_data`).
  * [helpers.py](../ETL/transform/helpers.py): parseo XML, utilidades de fechas/jerarquía, `_resolve_scd2_lookup` y `_prepare_fact_measures`.
  * [shared_dims.py](../ETL/transform/shared_dims.py): las 8 dimensiones conformadas.
  * [internet_sales.py](../ETL/transform/internet_sales.py): `DimCustomer` + `FactInternetSales`.
  * [reseller_sales.py](../ETL/transform/reseller_sales.py): `DimReseller` + `DimEmployee` + `FactResellerSales`.

### 12. ¿De dónde sale `DimDate` si en el OLTP no existe ninguna tabla de fechas?
* **Respuesta:** En `_build_dim_date()` ([ETL/transform/shared_dims.py](../ETL/transform/shared_dims.py)) tomamos el año mínimo y máximo entre `OrderDate`, `DueDate` y `ShipDate` de los pedidos (`2022–2025`), generamos años calendario completos con `pd.date_range("2022-01-01", "2025-12-31", freq="D")` (`1,461` días) y calculamos `DateKey` (`YYYYMMDD`), año, semestre, trimestre, mes y día (en inglés y español) más el calendario fiscal (inicia el 1 de julio).

### 13. ¿Cómo separa el ETL las ventas por Internet de las ventas por Revendedores?
* **Respuesta:** Con la bandera booleana `OnlineOrderFlag` de `Sales.SalesOrderHeader`:
  * `OnlineOrderFlag == True (1)` → venta directa a cliente individual → `FactInternetSales` ([ETL/transform/internet_sales.py](../ETL/transform/internet_sales.py)).
  * `OnlineOrderFlag == False (0)` → venta a tienda revendedora atendida por un vendedor → `FactResellerSales` ([ETL/transform/reseller_sales.py](../ETL/transform/reseller_sales.py)).

### 14. Explique cómo implementaron SCD Tipo 2 en `DimProduct` y `DimEmployee`, la jerarquía `ParentEmployeeKey` y el cruce con las ventas.
* **Respuesta:**
  * **`DimProduct` (606 filas):** en [ETL/transform/shared_dims.py](../ETL/transform/shared_dims.py) combinamos `Production.ProductCostHistory` y `Production.ProductListPriceHistory` con `Production.Product`. Cada tramo histórico `[StartDate, EndDate]` recibe un `ProductKey` único (`1..606`), y la versión activa (`EndDate IS NULL`) lleva `Status = 'Current'`.
  * **`DimEmployee` (296 filas + jerarquía recursiva):** en [ETL/transform/reseller_sales.py](../ETL/transform/reseller_sales.py) cruzamos `Employee` con `EmployeeDepartmentHistory` y `Department`. A partir de `OrganizationPath` calculamos la profundidad (`_org_depth`) y la ruta del jefe (`_parent_org_path`), y **ordenamos topológicamente por profundidad** antes de asignar `EmployeeKey` (`1..296`) para que cada jefe siempre tenga una llave menor que sus subordinados y la FK recursiva `ParentEmployeeKey` se inserte sin errores.
  * **Cruce temporal (*Point-in-Time Lookup*):** en `_resolve_scd2_lookup()` ([ETL/transform/helpers.py](../ETL/transform/helpers.py)), cada línea de venta busca la versión vigente en `OrderDate` (`StartDate <= OrderDate <= EndDate` o `EndDate IS NULL`). Si una venta ocurre fuera del rango histórico registrado, asigna la versión más cercana para no perder transacciones reales del OLTP.

### 15. *(Pregunta trampa clásica)* En el OLTP, `TaxAmt` (impuesto) y `Freight` (flete) están en `SalesOrderHeader` (por factura), pero la tabla de hechos está a nivel de línea (`SalesOrderDetail`). ¿Cómo evitaron que se multipliquen al sumar?
* **Respuesta:** Si copiáramos el `TaxAmt` del encabezado en una orden de 5 productos, al hacer `SUM(TaxAmt)` se quintuplicaría el impuesto. Por eso en `_prepare_fact_measures()` ([ETL/transform/helpers.py](../ETL/transform/helpers.py)) **prorrateamos proporcionalmente** cada línea según su peso en el subtotal del pedido:
  $$\text{TaxAmt}_{\text{línea}} = \text{TaxAmt}_{\text{pedido}} \times \frac{\text{SalesAmount}_{\text{línea}}}{\text{SubTotal}_{\text{pedido}}}$$
  (y la misma fórmula para `Freight`), garantizando que la suma de las líneas iguale el total real de la factura.

### 16. ¿Qué ocurre cuando `CurrencyRateID` es `NULL` en `SalesOrderHeader`?
* **Respuesta:** Cuando una venta se realiza directamente en dólares estadounidenses, el OLTP deja `CurrencyRateID IS NULL`. En `_prepare_fact_measures()` ([ETL/transform/helpers.py](../ETL/transform/helpers.py)) hacemos `LEFT JOIN` con `CurrencyRate` y rellenamos los nulos con `.fillna("USD")` antes de buscar su `CurrencyKey` en `DimCurrency`.

### 17. ¿Cómo se enlaza una venta de `FactResellerSales` con su sucursal (`DimReseller`), su ciudad y su país (`DimGeography`)?
* **Respuesta:**
  1. En `SalesOrderHeader`, el pedido tiene un `CustomerID`.
  2. En `Sales.Customer`, ese `CustomerID` apunta a un `StoreID`, que cruza con `ResellerKey` de `DimReseller` (las 701 tiendas de `Sales.Store`, enriquecidas con `FirstOrderYear` y `LastOrderYear`).
  3. En [ETL/transform/shared_dims.py](../ETL/transform/shared_dims.py), `DimGeography` se construye filtrando exclusivamente direcciones asociadas a clientes B2C y tiendas B2B (logrando exactamente las **655 ubicaciones** del DW oficial), y `DimReseller` se vincula vía `BusinessEntityAddress` (priorizando *Main Office*, `AddressTypeID = 3`) hacia `GeographyKey`.

---

## Bloque 4: Preguntas sobre Carga (`ETL/load.py`) e Integridad en SQL Server

### 18. ¿Por qué `LOAD_ORDER` tiene ese orden específico en `load.py`? ¿Qué pasa si intento cargar `FactInternetSales` de primera?
* **Respuesta:** Como las tablas en SQL Server tienen restricciones `FOREIGN KEY` reales, insertar `FactInternetSales` antes que sus dimensiones lanza un error de integridad referencial. Por eso `LOAD_ORDER` ([ETL/load.py](../ETL/load.py)) inserta:
  1. **Dimensiones independientes:** `DimDate`, `DimCurrency`, `DimPromotion`, `DimSalesTerritory`, `DimProductCategory`.
  2. **Dimensiones dependientes (Copo de Nieve):** `DimProductSubcategory` → `DimProduct`, `DimGeography` → `DimCustomer` / `DimReseller`, y `DimEmployee` (con orden topológico interno para su FK recursiva `ParentEmployeeKey`).
  3. **Tablas de hechos al final:** `FactInternetSales` y `FactResellerSales`.

### 19. ¿Por qué usaron `if_exists="append"` en lugar de `if_exists="replace"` en `to_sql`?
* **Respuesta:** Porque `if_exists="replace"` hace `DROP TABLE` y recrea la tabla desde Pandas **sin llaves primarias (`PK`) ni llaves foráneas (`FK`)**, destruyendo el modelo relacional de [sql/create_datamarts.sql](../sql/create_datamarts.sql). Con `if_exists="append"` (previa limpieza con `DELETE FROM` en orden inverso de `FK` en [ETL/load.py](../ETL/load.py)), conservamos intacta toda la integridad referencial.

### 20. ¿Qué pasa si el ETL falla a mitad de la carga (por ejemplo después de borrar las tablas)? ¿Queda la base vacía?
* **Respuesta:** No, porque toda la carga corre dentro de una transacción `with dw_engine.begin() as conn:` ([ETL/load.py](../ETL/load.py)). Si ocurre cualquier excepción, SQLAlchemy ejecuta `ROLLBACK` automático en SQL Server y deja la base exactamente como estaba antes de empezar.

### 21. ¿Para qué sirven `fast_executemany=True`, `chunksize=1000` y `_prepare_df_for_sqlserver`?
* **Respuesta:**
  * `fast_executemany=True` ([main.py](../main.py)) envía bloques de parámetros por ODBC en vez de 121,317 `INSERT` individuales uno por uno (reduce la carga de minutos a segundos).
  * `chunksize=1000` ([ETL/load.py](../ETL/load.py)) divide la inserción en lotes de 1,000 filas para no saturar memoria ni el log de transacciones.
  * `_prepare_df_for_sqlserver` ([ETL/load.py](../ETL/load.py)) convierte nulos de Pandas (`pd.NA`, `NaT`, `NaN`) en `None` de Python para que `pyodbc` los inserte como `NULL` sin errores de tipo.

---

## Bloque 5: Validación, Comparación con Microsoft y Preguntas en Vivo

### 22. ¿Cómo me demuestra que su ETL no perdió datos ni duplicó ventas?
* **Respuesta:** Con la **Consulta 1B** de [sql/validate_datamarts.sql](../sql/validate_datamarts.sql) (reconciliación directa contra `AdventureWorks2025`):
  * `Sales.SalesOrderDetail` tiene `121,317` líneas y **\$109,846,381.42**.
  * Nuestros datamarts suman `60,398 + 60,919 = 121,317` líneas (**diferencia = 0**), `0` llaves primarias duplicadas, `31,465` pedidos únicos exactos y **\$109,846,381.42** (**diferencia = \$0.00**).

### 23. Si comparamos su base con `AdventureWorksDW2025`, ¿por qué `FactResellerSales` tiene 60,919 filas en su ETL y 60,855 en el DW oficial?
* **Respuesta:** Como documentamos en [docs/hallazgos_comparacion_dw.md](hallazgos_comparacion_dw.md) y verificamos con la sección 5 de [sql/compare_with_dw.sql](../sql/compare_with_dw.sql), en el DW oficial de Microsoft **200 de las 606 versiones de `DimProduct` tienen un bug con `EndDate < StartDate`**. Por ese defecto, Microsoft descarta 64 líneas reales (23 órdenes, principalmente del vendedor `288`). Nuestro ETL construye la historia limpia desde el OLTP y conserva el 100% de las ventas reales. *(En las demás 10 tablas —incluyendo `FactInternetSales` con 60,398 filas, \$29,358,677.22 en ventas y \$17,277,793.58 en costo— coincidimos al 100% y al centavo con el DW oficial).*

### 24. *(Ejercicio típico en vivo)* "Abra SSMS y muéstreme las ventas de un trimestre o de una ciudad específica"
> [!IMPORTANT]
> Ten abierto [sql/validate_datamarts.sql](../sql/validate_datamarts.sql) en SSMS durante la sustentación:
> * **Si te pide filtrar un año/semestre/trimestre específico:** en la **Consulta 2**, agrega un `WHERE d.CalendarYear = 2024 AND d.CalendarQuarter = 2` antes del `GROUP BY` y presiona `F5`.
> * **Si te pide filtrar un país, ciudad o sucursal específica:** en la **Consulta 3**, agrega `WHERE g.EnglishCountryRegionName = 'Canada'` (o `WHERE g.City = 'Toronto'`) antes del `GROUP BY` y presiona `F5`.
> * **Si te pide ver el detalle con fecha, sucursal y producto:** ejecuta las **Consultas 4 y 5**.

### 25. *(Ejercicio típico en vivo)* "¿Si corro `python main.py` dos veces seguidas, se me duplican las 121,317 ventas?"
* **Respuesta:** **No.** El pipeline es **idempotente**: antes de insertar con `append`, `load.py` ejecuta `DELETE FROM` en orden inverso de llaves foráneas dentro de la misma transacción (o limpia solo el datamart elegido si se usa `--datamart internet` o `--datamart reseller`), por lo que siempre quedan exactamente las mismas filas sin duplicados.
