# Guía de Preparación para Sustentación Individual — AdventureWorks ETL

Esta guía reúne las preguntas más probables (conceptuales, de código, de diseño, de validación y "preguntas trampa" en vivo) que puede hacer el profesor durante la sustentación individual, con respuestas directas basadas exactamente en tu proyecto.

> [!TIP]
> **Cifras clave para tener claras en la cabeza:**
> * **13 tablas totales en destino:** 11 dimensiones (8 compartidas + 3 exclusivas) y 2 tablas de hechos.
> * **Granularidad:** 1 fila por línea de producto dentro de un pedido (`SalesOrderNumber` + `SalesOrderLineNumber`).
> * **Volumen exacto migrado:** `60,398` líneas (*Internet Sales*) + `60,919` líneas (*Reseller Sales*) = **`121,317` líneas** (100% de `Sales.SalesOrderDetail`, **0 pérdidas y 0 duplicados**).
> * **Ventas totales:** **\$29,358,677.22** (*Internet*) + **\$80,487,704.20** (*Reseller*) = **\$109,846,381.42**.

---

## Mapa Visual del Flujo y Modelo Dimensional

```mermaid
flowchart LR
    subgraph OLTP["Origen: AdventureWorks2025 (OLTP)"]
        S["Esquema Sales (Pedidos, Clientes, Tiendas, Monedas, Territorios)"]
        P["Esquema Production (Productos, Historial Costos/Precios, Categorías)"]
        PE["Esquema Person (Personas, Correos, Direcciones, Países)"]
        HR["Esquema HumanResources (Empleados, Historial Departamentos)"]
    end

    subgraph ETL["Pipeline Python (main.py)"]
        E["1. Extract (extract.py)"]
        T["2. Transform (transform.py)"]
        L["3. Load (load.py)"]
        E --> T --> L
    end

    subgraph DW["Destino: AdventureWorks_Datamarts (Constelación + Copo de Nieve)"]
        SD["8 Dimensiones Conformadas (DimDate, DimProduct SCD2, DimProductSubcategory, DimProductCategory, DimGeography, DimSalesTerritory, DimPromotion, DimCurrency)"]
        FI["Datamart 1: DimCustomer + FactInternetSales (OnlineOrderFlag = 1)"]
        FR["Datamart 2: DimReseller + DimEmployee SCD2 + FactResellerSales (OnlineOrderFlag = 0)"]
        SD --> FI
        SD --> FR
    end

    OLTP --> E
    L --> DW
```

---

## Bloque 1: Propósito del ETL y Diseño del Modelo Dimensional

### 1. ¿Cuál es el objetivo del ETL? ¿Por qué no hacer las consultas directamente sobre `AdventureWorks2025`?
* **Respuesta:** La base operacional (`AdventureWorks2025`) es un sistema **OLTP** diseñado para registrar transacciones rápidas del día a día, altamente normalizado (+70 tablas en varios esquemas), donde las ventas online y de revendedores están mezcladas, no existe tabla calendario (`DimDate`), y datos clave como la demografía de sucursales están dentro de columnas **XML**. El ETL integra, limpia y reestructura esos datos en un modelo **OLAP dimensional** (`AdventureWorks_Datamarts`) optimizado para consultas analíticas rápidas (agrupaciones por semestre/trimestre, país/ciudad/sucursal y categoría de producto).

### 2. ¿Qué tipo de esquema dimensional implementaron: Estrella, Copo de Nieve o Constelación?
* **Respuesta:** Es una combinación de **Constelación de Hechos** (*Fact Constellation*) y **Copo de Nieve** (*Snowflake*):
  * **Constelación de Hechos:** porque existen **2 tablas de hechos** (`FactInternetSales` y `FactResellerSales`) que comparten **8 dimensiones conformadas**.
  * **Copo de Nieve:** porque normalizamos explícitamente dos jerarquías:
    1. `DimProduct` → `DimProductSubcategory` → `DimProductCategory`
    2. `DimCustomer` / `DimReseller` → `DimGeography` → `DimSalesTerritory`

### 3. ¿Cuál es la granularidad de las tablas de hechos y cómo se garantiza en el código?
* **Respuesta:** La granularidad es **una línea de producto dentro de una orden de venta**, identificada por la llave primaria compuesta `(SalesOrderNumber, SalesOrderLineNumber)` definida en [create_datamarts.sql](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/sql/create_datamarts.sql#L266-L267). En [transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L483-L487) ordenamos por `["SalesOrderID", "SalesOrderDetailID"]` y generamos el consecutivo `1, 2, 3...` por pedido usando `df.groupby("SalesOrderID").cumcount() + 1`.

### 4. ¿Qué diferencia hay entre dimensiones conformadas y dimensiones exclusivas?
* **Respuesta:**
  * **Conformadas (compartidas por ambos datamarts — 8 tablas):** `DimDate`, `DimCurrency`, `DimPromotion`, `DimSalesTerritory`, `DimProductCategory`, `DimProductSubcategory`, `DimProduct` y `DimGeography`. Se construyen una sola vez en `build_shared_dimensions` ([transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L166-L426)) para garantizar que ambos canales usen exactamente las mismas llaves y definiciones.
  * **Exclusivas:** `DimCustomer` participa solo en *Internet Sales*; `DimReseller` (sucursales) y `DimEmployee` (vendedores) participan solo en *Reseller Sales*.

### 5. ¿Por qué `FactInternetSales` y `FactResellerSales` tienen 3 llaves hacia `DimDate` (`OrderDateKey`, `DueDateKey`, `ShipDateKey`)?
* **Respuesta:** Eso en modelado Kimball se llama ***Role-Playing Dimension*** (dimensión con múltiples roles). En lugar de duplicar 3 tablas de calendario en SQL Server, existe una sola `DimDate` física y la tabla de hechos tiene 3 llaves foráneas hacia ella para poder analizar ventas por fecha de pedido, fecha de vencimiento o fecha de envío.

### 6. ¿Qué diferencia hay entre llave subrogada (`*Key`) y llave natural/alterna (`*AlternateKey`)?
* **Respuesta:** La **llave natural o alterna** viene del sistema operacional (por ejemplo `CurrencyCode = 'USD'`, `ProductNumber = 'BK-M68B-38'` o `NationalIDNumber` del empleado). La **llave subrogada** (`CurrencyKey`, `ProductKey`, `EmployeeKey`, `GeographyKey`) es un entero secuencial (`1, 2, 3...`) generado por el ETL. Es indispensable para optimizar `JOIN`s numéricos y para soportar **SCD Tipo 2** (donde un mismo `ProductAlternateKey` aparece en varias filas con distinto `ProductKey`).

---

## Bloque 2: Preguntas sobre Extracción (`ETL/extract.py` y `main.py`)

### 7. ¿Por qué en `extract.py` escribieron las columnas explícitas en cada `SELECT` en lugar de hacer `SELECT *`?
* **Respuesta:** Por dos razones técnicas en [extract.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/extract.py#L40-L139):
  1. **Compatibilidad ODBC:** tablas de AdventureWorks como `Person.Address` contienen tipos espaciales CLR (`SpatialLocation` de tipo `geography`) y `HumanResources.Employee` tiene `OrganizationNode` (`hierarchyid`), los cuales lanzan error en `pyodbc` si se hace `SELECT *`.
  2. **Eficiencia de memoria:** solo cargamos a RAM las columnas que realmente participan en las dimensiones o medidas.

### 8. ¿Cómo extrajeron los datos del campo XML `Demographics` de las sucursales (`Sales.Store`)?
* **Respuesta:** En [extract.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/extract.py#L118-L122) convertimos el XML a texto desde SQL Server con `CAST(Demographics AS NVARCHAR(MAX)) AS Demographics`, y luego en `_parse_store_demographics` ([transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L63-L94)) lo parseamos con `xml.etree.ElementTree` para extraer `BusinessType`, `AnnualSales`, `AnnualRevenue` y `YearOpened`.

### 9. ¿Qué pasa internamente cuando ejecutan `python main.py --datamart internet` en lugar de `python main.py`?
* **Respuesta:** `argparse` en [main.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/main.py#L51-L69) pasa `datamart="internet"` a las 3 fases:
  * **Extract:** filtra desde SQL `WHERE OnlineOrderFlag = 1` tanto en `SalesOrderHeader` como en `SalesOrderDetail`, y omite las 5 consultas exclusivas de revendedores (`stores`, `employees`, `employee_dept_history`, `departments`, `sales_persons`).
  * **Transform:** ejecuta `build_shared_dimensions` + `build_internet_sales_datamart` (sin ejecutar `build_reseller_sales_datamart`).
  * **Load:** solo limpia y recarga `FactInternetSales` y `DimCustomer`, e inserta de forma incremental únicamente llaves faltantes en las dimensiones compartidas sin tocar `FactResellerSales`.

### 10. ¿Cómo manejan la configuración para que el código funcione en el PC de cualquier compañero sin conflictos en Git?
* **Respuesta:** En [main.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/main.py#L12-L25) implementamos `load_env_file()`, que carga variables desde un archivo local `.env` (excluido en `.gitignore`), mientras compartimos la plantilla [.env.example](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/.env.example) y el script DDL [create_datamarts.sql](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/sql/create_datamarts.sql).

---

## Bloque 3: Preguntas sobre Transformación (`ETL/transform.py`)

### 11. ¿De dónde sale `DimDate` si en el OLTP no existe ninguna tabla de fechas?
* **Respuesta:** En `_build_dim_date` ([transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L97-L163)) tomamos la fecha mínima y máxima entre `OrderDate`, `DueDate` y `ShipDate` de los pedidos (`2022–2025`), generamos años calendario completos con `pd.date_range("2022-01-01", "2025-12-31", freq="D")` (`1,461` días) y calculamos `DateKey` en formato entero `YYYYMMDD` (ej. `20240529`), año, semestre, trimestre, mes y día (en inglés y español) más el calendario fiscal.

### 12. ¿Cómo separa el ETL las ventas por Internet de las ventas por Revendedores?
* **Respuesta:** Con la bandera booleana `OnlineOrderFlag` de `Sales.SalesOrderHeader`:
  * `OnlineOrderFlag == True (1)` → venta directa a cliente individual → `FactInternetSales` ([transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L539-L541)).
  * `OnlineOrderFlag == False (0)` → venta a tienda/sucursal revendedora → `FactResellerSales` ([transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L646-L648)).

### 13. Explique cómo implementaron SCD Tipo 2 en `DimProduct` y `DimEmployee` y cómo cruzan las llaves con las ventas.
* **Respuesta:**
  * **`DimProduct` (606 filas):** combinamos `Production.ProductCostHistory` y `Production.ProductListPriceHistory` con `Production.Product` ([transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L255-L355)). Cada tramo histórico de vigencia `[StartDate, EndDate]` recibe un `ProductKey` único (`1..606`), y solo la versión activa (`EndDate IS NULL`) lleva `Status = 'Current'`.
  * **`DimEmployee` (296 filas):** cruzamos `HumanResources.Employee` con `HumanResources.EmployeeDepartmentHistory` y `Department` ([transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L703-L756)), generando una fila por etapa laboral (`EmployeeKey = 1..296`).
  * **Cruce temporal (*Point-in-Time Lookup*):** en `_resolve_scd2_lookup` ([transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L429-L473)), cada línea de venta no cruza solo por `ProductID` o `SalesPersonID`, sino verificando qué versión cumplía `StartDate <= OrderDate <= EndDate` (o `EndDate IS NULL`) en la fecha exacta del pedido. Si un producto descontinuado se liquidó después de su `EndDate`, el algoritmo toma su última versión histórica vigente para no perder ventas reales.

### 14. *(Pregunta trampa clásica)* En el OLTP, `TaxAmt` (impuesto) y `Freight` (flete) están en `SalesOrderHeader` (por factura), pero la tabla de hechos está a nivel de línea (`SalesOrderDetail`). ¿Cómo evitaron que se multipliquen al sumar?
* **Respuesta:** Si copiáramos el `TaxAmt` del encabezado en una orden de 5 productos, al hacer `SUM(TaxAmt)` se quintuplicaría el impuesto. Por eso en `_prepare_fact_measures` ([transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L525-L529)) **prorrateamos proporcionalmente** cada línea según su peso en el subtotal del pedido:
  $$\text{TaxAmt}_{\text{línea}} = \text{TaxAmt}_{\text{pedido}} \times \frac{\text{SalesAmount}_{\text{línea}}}{\text{SubTotal}_{\text{pedido}}}$$
  (y la misma fórmula para `Freight`), garantizando que la suma de las líneas iguale el total real de la factura.

### 15. ¿Qué ocurre cuando `CurrencyRateID` es `NULL` en `SalesOrderHeader`?
* **Respuesta:** En AdventureWorks OLTP, cuando una venta se realiza directamente en dólares estadounidenses no se registra tasa de cambio (`CurrencyRateID IS NULL`). En [transform.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/transform.py#L502-L514) hacemos `LEFT JOIN` con `CurrencyRate` y rellenamos los nulos con `.fillna("USD")` antes de buscar su `CurrencyKey` en `DimCurrency`.

### 16. ¿Cómo se enlaza una venta de `FactResellerSales` con su sucursal (`DimReseller`), su ciudad y su país (`DimGeography`)?
* **Respuesta:**
  1. En `SalesOrderHeader`, el pedido tiene un `CustomerID`.
  2. En `Sales.Customer`, ese `CustomerID` apunta a un `StoreID`, que cruza con `ResellerKey` de `DimReseller` (las 701 tiendas de `Sales.Store`).
  3. Cada tienda en `DimReseller` se vinculó mediante `Person.BusinessEntityAddress` (priorizando *Main Office*, `AddressTypeID = 3`) y la tabla puente `address_to_geo` hacia `GeographyKey` de `DimGeography`, donde viven `City`, `StateProvinceName` y `EnglishCountryRegionName` (país).

---

## Bloque 4: Preguntas sobre Carga (`ETL/load.py`) e Integridad en SQL Server

### 17. ¿Por qué `LOAD_ORDER` tiene ese orden específico en `load.py`? ¿Qué pasa si intento cargar `FactInternetSales` de primera?
* **Respuesta:** Como las tablas en SQL Server tienen restricciones `FOREIGN KEY` reales, si intentamos insertar `FactInternetSales` antes que sus dimensiones, SQL Server rechaza la carga con un error de violación de llave foránea. Por eso `LOAD_ORDER` ([load.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/load.py#L20-L34)) inserta:
  1. **Dimensiones independientes:** `DimDate`, `DimCurrency`, `DimPromotion`, `DimSalesTerritory`, `DimProductCategory`.
  2. **Dimensiones dependientes (Copo de Nieve):** `DimProductSubcategory` → `DimProduct`, `DimGeography` → `DimCustomer` / `DimReseller`, y `DimEmployee`.
  3. **Tablas de hechos al final:** `FactInternetSales` y `FactResellerSales`.

### 18. ¿Por qué usaron `if_exists="append"` en lugar de `if_exists="replace"` en `to_sql`?
* **Respuesta:** Porque `if_exists="replace"` ejecuta un `DROP TABLE` en SQL Server y vuelve a crear la tabla desde Pandas **sin llaves primarias (`PK`) ni llaves foráneas (`FK`)**, destruyendo el modelo relacional definido en [create_datamarts.sql](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/sql/create_datamarts.sql). Con `if_exists="append"` (previa limpieza con `DELETE FROM` en orden inverso de `FK` en [load.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/load.py#L118-L126)), conservamos intacta toda la estructura e integridad referencial.

### 19. ¿Qué pasa si el ETL falla a mitad de la carga (por ejemplo después de borrar las tablas)? ¿Queda la base vacía?
* **Respuesta:** No, porque toda la carga corre dentro de un bloque transaccional `with dw_engine.begin() as conn:` ([load.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/load.py#L116)). Si ocurre cualquier excepción antes de terminar, SQLAlchemy ejecuta `ROLLBACK` automático en SQL Server y deja los datos exactamente como estaban antes de iniciar.

### 20. ¿Para qué sirven `fast_executemany=True`, `chunksize=1000` y `_prepare_df_for_sqlserver`?
* **Respuesta:**
  * `fast_executemany=True` ([main.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/main.py#L46-L48)) envía arreglos de parámetros en bloque por ODBC en vez de ejecutar 121,317 `INSERT` individuales uno por uno (reduce la carga de minutos a ~20 segundos).
  * `chunksize=1000` ([load.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/load.py#L69)) divide la inserción en lotes de 1,000 filas para no saturar memoria ni el log de transacciones.
  * `_prepare_df_for_sqlserver` ([load.py](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/ETL/load.py#L37-L54)) convierte tipos nulos propios de Pandas (`pd.NA`, `NaT`, `NaN`) en `None` nativo de Python para que `pyodbc` los inserte como `NULL` en SQL Server sin errores de tipo.

---

## Bloque 5: Validación, Salidas y Preguntas Prácticas en Vivo

### 21. ¿Cómo me demuestra que su ETL no perdió datos ni duplicó ventas?
* **Respuesta:** Con la **Consulta 1B** de [validate_datamarts.sql](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/sql/validate_datamarts.sql#L28-L89) (reconciliación directa contra el OLTP `AdventureWorks2025`):
  * `Sales.SalesOrderDetail` tiene `121,317` líneas y **\$109,846,381.42**.
  * Nuestros datamarts suman `60,398 + 60,919 = 121,317` líneas (**diferencia = 0**), `0` llaves primarias duplicadas, `31,465` pedidos únicos exactos y **\$109,846,381.42** (**diferencia = \$0.00**).

### 22. Si comparamos su base con `AdventureWorksDW2025`, ¿por qué `FactResellerSales` tiene 60,919 filas en su ETL y 60,855 en el DW oficial?
* **Respuesta:** Porque en `AdventureWorks2025` (OLTP) existen 23 pedidos de revendedores (64 líneas, vendedor `288`) donde se liquidaron productos descontinuados un día después de su `EndDate` (`2024-05-28`). El ETL de muestra de Microsoft hizo un filtro de fechas sin respaldo y perdió esas 64 líneas reales; nuestro cruce SCD Tipo 2 les asigna la última versión histórica vigente del producto para mantener el 100% de fidelidad contable con el OLTP. *(Además, en `FactInternetSales` coincidimos con el DW oficial en 60,398 filas, \$29,358,677.22 de ventas y \$17,277,793.58 de costo con \$0.00 de diferencia).*

### 23. *(Ejercicio típico en vivo)* "Abra SSMS y muéstreme las ventas de un trimestre o de una ciudad específica"
> [!IMPORTANT]
> Ten abierto [validate_datamarts.sql](file:///c:/Users/MSI%20GP66/OneDrive/Documents/Github/AdventureWorks-ETL-project/sql/validate_datamarts.sql) en SSMS durante la sustentación:
> * **Si te pide filtrar un año/semestre/trimestre específico:** en la **Consulta 2**, agrega un `WHERE d.CalendarYear = 2024 AND d.CalendarQuarter = 2` antes del `GROUP BY` y presiona `F5`.
> * **Si te pide filtrar un país, ciudad o sucursal específica:** en la **Consulta 3**, agrega `WHERE g.EnglishCountryRegionName = 'Canada'` (o `WHERE g.City = 'Toronto'`) antes del `GROUP BY` y presiona `F5`.
> * **Si te pide ver el detalle con fecha, sucursal y producto:** ejecuta las **Consultas 4 y 5**.

### 24. *(Ejercicio típico en vivo)* "¿Si corro `python main.py` dos veces seguidas, se me duplican las 121,317 ventas?"
* **Respuesta:** **No.** El pipeline es **idempotente**: antes de insertar con `append`, `load.py` ejecuta `DELETE FROM` en orden inverso de llaves foráneas dentro de la misma transacción (o limpia solo el datamart elegido si se usa `--datamart internet` o `--datamart reseller`), por lo que siempre quedan exactamente las mismas filas sin duplicados.
