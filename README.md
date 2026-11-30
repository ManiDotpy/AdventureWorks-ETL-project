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
│   ├── __init__.py      # Inicializador del paquete ETL
│   ├── extract.py       # Extracción de tablas desde AdventureWorks OLTP
│   ├── transform.py     # Limpieza, reglas de negocio y construcción dimensional
│   └── load.py          # Carga de dimensiones y tablas de hechos en SQL Server
├── .gitignore           # Exclusión de .venv, caché y archivos locales
├── LICENSE              # Licencia del proyecto
├── main.py              # Orquestador principal del pipeline ETL
├── README.md            # Documentación del proyecto
└── requirements.txt     # Dependencias de Python del proyecto
```

---

## Modelo Dimensional Implementado

* **Granularidad:** Línea de pedido asociada a un producto específico (`SalesOrderNumber` + `SalesOrderLineNumber`).
* **Tablas de Hechos:**
  * `FactInternetSales`: Ventas directas a clientes finales (`OnlineOrderFlag = 1`).
  * `FactResellerSales`: Ventas indirectas a revendedores (`OnlineOrderFlag = 0`).
* **Dimensiones Compartidas (Conformadas):** `DimDate`, `DimProduct`, `DimPromotion`, `DimCurrency`, `DimSalesTerritory`.
* **Dimensiones Específicas:** `DimCustomer` (*Internet Sales*), `DimReseller` y `DimEmployee` (*Reseller Sales*).
* **Jerarquías Normalizadas (Copo de Nieve):** `DimProductSubcategory`, `DimProductCategory` y `DimGeography`.

---

## Configuración de Conexión y Ejecución

1. Abre `main.py` y ajusta el nombre de tu servidor local y bases de datos si es necesario:

```python
SERVER = "localhost"
OLTP_DB = "AdventureWorks2022"
DW_DB = "AdventureWorks_Datamarts"
```

2. Con el entorno virtual `.venv` activado, ejecuta el pipeline completo desde la raíz del proyecto:

```bash
python main.py
```

---

## Lista de Tareas Pendientes (Entregable Ítem 4 — 18 de Noviembre)

### 1. Base de Datos Destino (SQL Server)
- [ ] Crear la base de datos destino vacía en SQL Server (`AdventureWorks_Datamarts`).
- [ ] Crear el script DDL (`.sql`) con las tablas de las 11 dimensiones y 2 tablas de hechos, definiendo llaves primarias (`PK`) y llaves foráneas (`FK`).

### 2. Extracción (`ETL/extract.py`)
- [ ] Agregar las consultas SQL faltantes para clientes y empleados (`Person.Person`, `HumanResources.Employee`, `Sales.SalesPerson`).
- [ ] Agregar las consultas SQL para revendedores (`Sales.Store`).
- [ ] Agregar las consultas SQL para geografía (`Person.Address`, `Person.BusinessEntityAddress`, `Person.StateProvince`, `Person.CountryRegion`).
- [ ] Agregar las consultas SQL para promociones y monedas (`Sales.SpecialOffer`, `Sales.Currency`, `Sales.CurrencyRate`).

### 3. Transformación (`ETL/transform.py`)
- [ ] Construir las dimensiones compartidas: `DimDate`, `DimProduct`, `DimPromotion`, `DimCurrency` y `DimSalesTerritory`.
- [ ] Construir las dimensiones específicas: `DimCustomer`, `DimReseller` y `DimEmployee`.
- [ ] Construir las dimensiones normalizadas de jerarquía (Copo de Nieve): `DimProductSubcategory`, `DimProductCategory` y `DimGeography`.
- [ ] Realizar el cruce de llaves subrogadas (*lookups* con `pd.merge`) entre dimensiones y hechos.
- [ ] Calcular y validar las 10 medidas (`OrderQuantity`, `UnitPrice`, `ExtendedAmount`, `DiscountAmount`, `ProductStandardCost`, `TotalProductCost`, `SalesAmount`, `TaxAmt`, `Freight`, `UnitPriceDiscountPct`) manteniendo la granularidad por línea de pedido (`SalesOrderNumber` + `SalesOrderLineNumber`).

### 4. Carga (`ETL/load.py`)
- [ ] Definir el orden estricto de inserción en `load_order` (dimensiones independientes → jerarquías → hechos).
- [ ] Cambiar `if_exists="replace"` a `if_exists="append"` una vez creadas las tablas con restricciones PK / FK en SQL Server.
- [ ] Validar integridad referencial y conteo de filas cargadas en ambos datamarts.

