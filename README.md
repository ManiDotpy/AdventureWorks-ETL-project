# AdventureWorks ETL Project

Herramienta ETL desarrollada en Python para extraer datos desde la base de datos operacional (**AdventureWorks OLTP**), transformarlos según el modelo dimensional definido y cargarlos en los datamarts de **Ventas por Internet (*Internet Sales*)** y **Ventas por Revendedores (*Reseller Sales*)** en SQL Server.

**Universidad del Valle**  
Facultad de Ingeniería — Escuela de Ingeniería de Sistemas y Computación  
**Asignatura:** Introducción a Ciencia de Datos (2026)  
**Profesor:** Oswaldo Solarte Pabón Ph.D.

---

## Integrantes

* Samuel Arenas Valencia
* Juan Manuel Ampudia Jaramillo
* Nicolás David Córdoba Osorio
* Esteban Andrés Espinosa Aragon
* Kevin Andres Giron Villegas

---

## Estructura del Repositorio

```text
AdventureWorks-ETL-project/
├── ETL/
│   ├── __init__.py               # Inicializador del paquete ETL
│   ├── extract.py                # Extracción de 24 tablas desde AdventureWorks OLTP
│   ├── transform/                # Subpaquete de transformación dimensional
│   │   ├── __init__.py           # Orquestador: expone transform_data()
│   │   ├── helpers.py            # Parseo XML, fechas, SCD Tipo 2 y medidas de hechos
│   │   ├── shared_dims.py        # 8 dimensiones conformadas (DimDate, DimProduct, DimGeography, etc.)
│   │   ├── internet_sales.py     # Datamart 1: DimCustomer + FactInternetSales
│   │   └── reseller_sales.py     # Datamart 2: DimReseller + DimEmployee + FactResellerSales
│   └── load.py                   # Carga transaccional ordenada en SQL Server
├── sql/
│   ├── create_datamarts.sql      # Script DDL (11 dimensiones + 2 hechos con PK y FK)
│   ├── validate_datamarts.sql    # Consultas SQL de validación y análisis
│   └── compare_with_dw.sql       # Comparación del DW del ETL contra el DW oficial de Microsoft
├── powerbi/
│   ├── GUIA_DASHBOARD.md         # Guía de modelado, medidas DAX y páginas del dashboard
│   └── design/                   # Tema visual JSON, fondos, logos y recursos gráficos
├── docker/                       # SQL Server en Docker con las 3 bases listas (opcional)
│   ├── docker-compose.yml        # Contenedor SQL Server 2025 + job de inicialización
│   ├── init/init-db.sh           # Restaura OLTP y DW oficial, y crea el DW del ETL vacío
│   ├── backup/                   # Aquí van los .bak (ignorados por Git)
│   └── README.md                 # Puertos, credenciales y uso del contenedor
├── docs/                         # Enunciado, entregas y documentación de hallazgos
│   ├── enunciado_proyecto.pdf
│   ├── Proyecto_ciencia_de_datos_entrega_1.pdf   # Entrega 1: descripción del OLTP
│   ├── Proyecto_ciencia_de_datos__entrega_2.pdf  # Entrega 2: modelo dimensional
│   └── hallazgos_comparacion_dw.md               # Diferencias ETL vs DW oficial y su justificación
├── .env.example                  # Plantilla de configuración local para cada integrante
├── .gitattributes                # Finales de línea LF para scripts .sh
├── .gitignore                    # Exclusión de .venv, .env, backups (.bak) y caché
├── LICENSE                       # Licencia del proyecto
├── main.py                       # Orquestador principal del pipeline ETL (--datamart)
├── README.md                     # Documentación del proyecto
├── requirements.txt              # Dependencias de Python del proyecto
└── visualization.pbix            # Reporte interactivo en Power BI
```

---

## Modelo Dimensional Implementado

* **Granularidad:** Línea de pedido asociada a un producto específico (`SalesOrderNumber` + `SalesOrderLineNumber`).
* **Tablas de Hechos:**
  * `FactInternetSales`: Ventas directas a clientes finales (`OnlineOrderFlag = 1`).
  * `FactResellerSales`: Ventas indirectas a revendedores / sucursales (`OnlineOrderFlag = 0`).
* **Dimensiones Compartidas (Conformadas):** `DimDate`, `DimProduct`, `DimPromotion`, `DimCurrency`, `DimSalesTerritory`.
* **Dimensiones Específicas:** `DimCustomer` (*Internet Sales*), `DimReseller` y `DimEmployee` (*Reseller Sales*).
* **Jerarquías Normalizadas (Copo de Nieve):** `DimProductSubcategory`, `DimProductCategory` y `DimGeography`.

---

## Configuración de Conexión y Ejecución

1. Ejecuta [`sql/create_datamarts.sql`](sql/create_datamarts.sql) una vez en **SQL Server Management Studio (SSMS)** para crear la base de datos destino `AdventureWorks_Datamarts` con las 11 dimensiones, 2 tablas de hechos y todas sus restricciones `PK`/`FK`.

2. Copia `.env.example` como `.env` en la raíz del proyecto y ajusta los valores de tu instancia local:

```env
SQL_SERVER=localhost\SQLEXPRESS
OLTP_DB=AdventureWorks2025
DW_DB=AdventureWorks_Datamarts
ODBC_DRIVER=ODBC Driver 17 for SQL Server
```

3. Con el entorno virtual `.venv` activado, ejecuta el pipeline desde la raíz del proyecto (puedes correr ambos datamarts juntos o uno específico):

```bash
# Ejecutar ambos datamarts (Internet Sales + Reseller Sales)
python main.py

# Ejecutar únicamente el datamart de Ventas por Internet
python main.py --datamart internet

# Ejecutar únicamente el datamart de Ventas por Revendedores (Sucursales)
python main.py --datamart reseller
```

4. Opcionalmente, ejecuta [`sql/validate_datamarts.sql`](sql/validate_datamarts.sql) en SSMS para comprobar conteos de filas, ventas por tiempo (año, semestre, trimestre, mes), ventas por sucursal (país, ciudad, sucursal) y detalle de ventas cruzado con las dimensiones.

---

## Lista de Tareas (Entregable Ítem 4 — 18 de Noviembre)

### 1. Base de Datos Destino (SQL Server)
- [x] Crear la base de datos destino vacía en SQL Server (`AdventureWorks_Datamarts`).
- [x] Crear el script DDL (`.sql`) con las tablas de las 11 dimensiones y 2 tablas de hechos, definiendo llaves primarias (`PK`) y llaves foráneas (`FK`).

### 2. Extracción (`ETL/extract.py`)
- [x] Agregar las consultas SQL faltantes para clientes y empleados (`Person.Person`, `HumanResources.Employee`, `Sales.SalesPerson`).
- [x] Agregar las consultas SQL para revendedores (`Sales.Store`).
- [x] Agregar las consultas SQL para geografía (`Person.Address`, `Person.BusinessEntityAddress`, `Person.StateProvince`, `Person.CountryRegion`).
- [x] Agregar las consultas SQL para promociones y monedas (`Sales.SpecialOffer`, `Sales.Currency`, `Sales.CurrencyRate`).

### 3. Transformación (`ETL/transform/`)
- [x] Construir las dimensiones compartidas: `DimDate`, `DimProduct`, `DimPromotion`, `DimCurrency` y `DimSalesTerritory`.
- [x] Construir las dimensiones específicas: `DimCustomer`, `DimReseller` y `DimEmployee`.
- [x] Construir las dimensiones normalizadas de jerarquía (Copo de Nieve): `DimProductSubcategory`, `DimProductCategory` y `DimGeography`.
- [x] Realizar el cruce de llaves subrogadas (*lookups* con `pd.merge`) entre dimensiones y hechos.
- [x] Calcular y validar las 10 medidas (`OrderQuantity`, `UnitPrice`, `ExtendedAmount`, `DiscountAmount`, `ProductStandardCost`, `TotalProductCost`, `SalesAmount`, `TaxAmt`, `Freight`, `UnitPriceDiscountPct`) manteniendo la granularidad por línea de pedido (`SalesOrderNumber` + `SalesOrderLineNumber`).

### 4. Carga (`ETL/load.py`)
- [x] Definir el orden estricto de inserción en `load_order` (dimensiones independientes → jerarquías → hechos).
- [x] Cambiar `if_exists="replace"` a `if_exists="append"` una vez creadas las tablas con restricciones PK / FK en SQL Server.
- [x] Validar integridad referencial y conteo de filas cargadas en ambos datamarts.

---

## Cómo Funciona el Pipeline de ETL

El proyecto implementa **una sola herramienta ETL modular** (`main.py`) que construye un **esquema constelación de hechos** con **2 datamarts** (*Internet Sales* y *Reseller Sales*) que comparten 8 dimensiones conformadas y se separan por la columna `OnlineOrderFlag` del OLTP.

### Arquitectura por fases

1. **Extracción (`ETL/extract.py`)**
   * Lee únicamente las columnas necesarias de 24 tablas de `AdventureWorks2025`, evitando tipos CLR no soportados por ODBC (`geography` en `Person.Address`) y convirtiendo a texto los campos especiales requeridos (`CAST(Demographics AS NVARCHAR(MAX))` en `Person.Person` y `Sales.Store`, y `OrganizationNode.ToString()` en `HumanResources.Employee`).
   * Si se ejecuta `--datamart internet` o `--datamart reseller`, filtra `SalesOrderHeader` y `SalesOrderDetail` directamente en SQL y omite las tablas exclusivas del otro datamart.

2. **Transformación (`ETL/transform/`)**
   * **`shared_dims.py` (`build_shared_dimensions`):** genera las **8 dimensiones conformadas** compartidas por ambos datamarts:
     * `DimDate`: calendario completo (1.461 días, 2022–2025) con `DateKey` (`YYYYMMDD`), atributos calendario y fiscales en inglés y español.
     * `DimProduct` → `DimProductSubcategory` → `DimProductCategory`: jerarquía Copo de Nieve del catálogo de productos. **`DimProduct` implementa SCD Tipo 2** (606 versiones históricas combinando `ProductCostHistory` y `ProductListPriceHistory` con cruce temporal *Point-in-Time* según `OrderDate`).
     * `DimGeography` → `DimSalesTerritory`: 655 ubicaciones únicas filtradas a clientes y revendedores, enlazadas a los 11 territorios comerciales (incluyendo la fila convencional `'NA'` del DW oficial).
     * `DimPromotion` (16 ofertas) y `DimCurrency` (105 monedas).
   * **`internet_sales.py` (`build_internet_sales_datamart`):** filtra `OnlineOrderFlag = 1`, construye **`DimCustomer`** (18.484 clientes con 12 atributos demográficos parseados del XML `Person.Person.Demographics`, enlazado a `DimGeography`) y **`FactInternetSales`**.
   * **`reseller_sales.py` (`build_reseller_sales_datamart`):** filtra `OnlineOrderFlag = 0`, construye **`DimReseller`** (701 tiendas con atributos del XML `Sales.Store.Demographics` —incluyendo `BusinessType`, `NumberEmployees`, `AnnualSales`, `AnnualRevenue`, `YearOpened`— más `FirstOrderYear` y `LastOrderYear`), **`DimEmployee` con SCD Tipo 2 y jerarquía recursiva `ParentEmployeeKey`** (296 versiones a partir de `EmployeeDepartmentHistory` + `Department` + `OrganizationNode`) y **`FactResellerSales`**.
   * **`helpers.py`:** centraliza el parseo XML (`_parse_person_demographics`, `_parse_store_demographics`), utilidades de fechas y jerarquía organizacional, `_resolve_scd2_lookup` y `_prepare_fact_measures`, manteniendo la granularidad por línea de pedido (`SalesOrderNumber` + `SalesOrderLineNumber`) y las **10 medidas**:
     * `OrderQuantity`, `UnitPrice`, `ExtendedAmount` (`OrderQuantity × UnitPrice`), `UnitPriceDiscountPct`, `DiscountAmount` (`ExtendedAmount × UnitPriceDiscountPct`), `ProductStandardCost`, `TotalProductCost` (`OrderQuantity × ProductStandardCost`), `SalesAmount` (`LineTotal`), `TaxAmt` y `Freight` (estos dos últimos prorrateados proporcionalmente según `SalesAmount / SubTotal`).

3. **Carga (`ETL/load.py`)**
   * Inserta todas las tablas con `if_exists="append"` respetando el orden estricto de llaves foráneas (`LOAD_ORDER`: dimensiones independientes → jerarquías Copo de Nieve → tablas de hechos), conservando intactas todas las `PK` y `FK` en SQL Server.
   * En modo **`all`**, limpia primero las 13 tablas en orden inverso de `FK` y recarga todo desde cero.
   * En modo **`internet`** o **`reseller`**, limpia y recarga únicamente las tablas exclusivas de ese datamart e inserta solo llaves faltantes en las dimensiones compartidas, sin borrar ni afectar el otro datamart.

---

## Guía de Uso y Verificación Manual (Para Todo el Equipo)

Cada integrante trabaja con su propia instancia local de SQL Server. Las bases de datos y archivos `.bak` **no** se suben a GitHub; el repositorio comparte el código Python y los scripts `.sql`.

### 1. Prerrequisitos
* **SQL Server 2025** (Express o Developer) instalado y corriendo localmente.
* **SQL Server Management Studio (SSMS)**.
* **Python 3.11+** con entorno virtual configurado:

```powershell
# Crear y activar el entorno virtual 
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt
```

### 2. Preparar SQL Server (una sola vez por equipo)

> **Opción rápida con Docker:** en lugar de los pasos de abajo, puedes levantar las 3 bases de datos (OLTP, DW oficial y DW del ETL vacío) con un solo comando. Copia los `.bak` en `docker/backup/` y ejecuta `docker compose up -d` dentro de `docker/`. Puertos, credenciales y configuración del `.env` en [`docker/README.md`](docker/README.md).

Instalación manual:

1. Abre **SSMS** y conéctate a tu instancia local (por ejemplo `localhost\SQLEXPRESS`, marcando **Trust server certificate**).
2. Restaura el backup **`AdventureWorks2025.bak`** (clic derecho en *Databases → Restore Database → Device*). Opcionalmente restaura también **`AdventureWorksDW2025.bak`** si deseas comparar tus totales contra el Data Warehouse oficial.
3. Abre [`sql/create_datamarts.sql`](sql/create_datamarts.sql) en SSMS y ejecútalo (`F5`). Esto crea la base de datos **`AdventureWorks_Datamarts`** y las 13 tablas con todas sus `PK` y `FK`.

### 3. Configurar tu `.env` local
Copia `.env.example` como `.env` en la raíz del proyecto (este archivo está ignorado por Git para no generar conflictos entre compañeros) y coloca el nombre de tu servidor:

```env
SQL_SERVER=localhost\SQLEXPRESS (quiten el \SQLEXPRESS si no tienen esa version de motor sql y dejen el localhost solo)
OLTP_DB=AdventureWorks2025
DW_DB=AdventureWorks_Datamarts
ODBC_DRIVER=ODBC Driver 17 for SQL Server
```

Si usas autenticación SQL (por ejemplo, el contenedor Docker), agrega `SQL_USER` y `SQL_PASSWORD`. Si no se definen, se usa autenticación de Windows.

> **Driver ODBC:** se requiere **ODBC Driver 17 o 18 for SQL Server**. El driver `SQL Server` que viene con Windows no es compatible con SQLAlchemy y la carga falla.

### 4. Probar el ETL manualmente desde la terminal
Con `.venv` activado en la raíz del proyecto, prueba los 3 modos de ejecución:

```powershell
# 1. Recarga completa de ambos datamarts (Internet Sales + Reseller Sales)
python main.py

# 2. Recarga solo del datamart de Ventas por Internet (sin tocar Reseller Sales)
python main.py --datamart internet

# 3. Recarga solo del datamart de Ventas por Revendedores (sin tocar Internet Sales)
python main.py --datamart reseller
```

Al finalizar cada corrida debes ver en consola el detalle `[EXTRACT]`, `[TRANSFORM]` y `[LOAD]` con el conteo de filas por tabla y el mensaje:  
`=== Pipeline ETL (...) finalizado con éxito. ===`

### 5. Verificar los datos manualmente en SSMS
1. Abre [`sql/validate_datamarts.sql`](sql/validate_datamarts.sql) en **SSMS** y ejecútalo.
2. El script devuelve 5 bloques de resultados para comprobar todo lo solicitado:
   * **Consulta 1 (Conteo de filas e integridad):** valida que las 13 tablas estén pobladas con los conteos exactos.
   * **Consulta 2 (Ventas a través del tiempo):** total de ventas y unidades por **año, semestre, trimestre y mes** en ambos canales.
   * **Consulta 3 (Ventas a través de sucursales):** total de pedidos, unidades y ventas por **país, ciudad y sucursal específica** (`DimReseller` + `DimGeography`).
   * **Consultas 4 y 5 (Detalle de venta con dimensiones):** muestran el detalle línea por línea cruzando **fecha, sucursal/cliente, geografía y producto (categoría y subcategoría)** junto con las medidas.

#### Valores de referencia esperados tras la carga

| Tabla | Filas esperadas | Validación de negocio |
| :--- | ---: | :--- |
| `DimDate` | 1,461 | 4 años completos (`2022`–`2025`) |
| `DimCurrency` / `DimPromotion` / `DimSalesTerritory` | 105 / 16 / **11** | Dimensiones conformadas (`DimSalesTerritory` incluye fila `'NA'`) |
| `DimProductCategory` / `DimProductSubcategory` / `DimProduct` | 4 / 37 / **606** | Jerarquía Copo de Nieve (`DimProduct` con **SCD Tipo 2**) |
| `DimGeography` | **655** | Ubicaciones únicas de clientes y revendedores (0 diferencia vs. DW oficial) |
| `DimCustomer` | 18,484 | Clientes de Internet Sales con 12 atributos demográficos (XML) |
| `DimReseller` / `DimEmployee` | 701 / **296** | Sucursales y empleados (`DimEmployee` con **SCD Tipo 2** y `ParentEmployeeKey`) |
| `FactInternetSales` | **60,398** | Total `SalesAmount`: **$29,358,677.22** \| `TotalProductCost`: **$17,277,793.58** |
| `FactResellerSales` | **60,919** | Total `SalesAmount`: **$80,487,704.20** \| `TotalProductCost`: **$80,010,807.23** |
| **Total líneas de pedido (`SalesOrderDetail`)** | **121,317** | **100% de las líneas del OLTP migradas sin pérdidas** |

### 6. Comparar contra el DW oficial de Microsoft
Ejecuta [`sql/compare_with_dw.sql`](sql/compare_with_dw.sql) con las bases `AdventureWorks_Datamarts` y `AdventureWorksDW2025` en el mismo servidor. Las diferencias encontradas (fechas desplazadas, líneas de Reseller que el DW oficial descarta, cálculo de impuestos y flete, entre otras) y por qué el resultado no es idéntico están documentadas en [`docs/hallazgos_comparacion_dw.md`](docs/hallazgos_comparacion_dw.md).

---

## Documentación y Visualización

En [`docs/`](docs/) y [`powerbi/`](powerbi/) se encuentran:

* [`docs/enunciado_proyecto.pdf`](docs/enunciado_proyecto.pdf): enunciado del proyecto.
* [`docs/Proyecto_ciencia_de_datos_entrega_1.pdf`](docs/Proyecto_ciencia_de_datos_entrega_1.pdf): descripción del OLTP y selección de las tablas de origen.
* [`docs/Proyecto_ciencia_de_datos__entrega_2.pdf`](docs/Proyecto_ciencia_de_datos__entrega_2.pdf): modelo dimensional, datamarts y jerarquías.
* [`docs/hallazgos_comparacion_dw.md`](docs/hallazgos_comparacion_dw.md): comparación del DW generado por el ETL contra el DW oficial y justificación de cada diferencia.
* [`powerbi/GUIA_DASHBOARD.md`](powerbi/GUIA_DASHBOARD.md) y [`visualization.pbix`](visualization.pbix): guía paso a paso (modelado, medidas DAX, páginas) y archivo de Power BI.


