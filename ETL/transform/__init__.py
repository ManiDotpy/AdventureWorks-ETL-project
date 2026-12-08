import pandas as pd

from ETL.transform.internet_sales import build_internet_sales_datamart
from ETL.transform.reseller_sales import build_reseller_sales_datamart
from ETL.transform.shared_dims import build_shared_dimensions


def transform_data(
    raw_data: dict[str, pd.DataFrame], datamart: str = "all"
) -> dict[str, pd.DataFrame]:
    """
    Orquesta la transformación del modelo dimensional Copo de Nieve según el datamart
    seleccionado: 'all' (ambos), 'internet' (Internet Sales) o 'reseller' (Reseller Sales).
    """
    if datamart not in ("all", "internet", "reseller"):
        raise ValueError(f"Datamart inválido: {datamart}. Usa 'all', 'internet' o 'reseller'.")

    shared_dims, lookups = build_shared_dimensions(raw_data)
    transformed: dict[str, pd.DataFrame] = dict(shared_dims)

    if datamart in ("all", "internet"):
        transformed.update(build_internet_sales_datamart(raw_data, shared_dims, lookups))

    if datamart in ("all", "reseller"):
        transformed.update(build_reseller_sales_datamart(raw_data, shared_dims, lookups))

    print(f"[TRANSFORM] Transformación completada para datamart='{datamart}'.")
    return transformed


__all__ = [
    "build_shared_dimensions",
    "build_internet_sales_datamart",
    "build_reseller_sales_datamart",
    "transform_data",
]
