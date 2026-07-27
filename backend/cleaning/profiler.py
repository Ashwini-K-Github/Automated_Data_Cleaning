import pandas as pd
import numpy as np

def is_valid_phone(val) -> bool:
    if pd.isna(val) or str(val).strip() == "" or str(val).lower() in ["nan", "none", "unknown", "n/a", "na", "-", "?", "missing"]:
        return False
    v_str = str(val).strip()
    if v_str.endswith(".0"):
        v_str = v_str[:-2]
    if "e+" in v_str.lower():
        try:
            v_str = str(int(float(val)))
        except:
            pass
    return v_str.isdigit() and len(v_str) == 10

def profile_dataset(df: pd.DataFrame) -> dict:
    """
    Module 2: Dataset Profiling
    Analyzes the structural and content characteristics of the dataset.
    """
    if df is None:
        return {}

    num_rows = len(df)
    num_cols = len(df.columns)
    
    # Calculate memory usage
    memory_usage_bytes = df.memory_usage(deep=True).sum()
    if memory_usage_bytes < 1024:
        memory_usage_str = f"{memory_usage_bytes} B"
    elif memory_usage_bytes < 1024 * 1024:
        memory_usage_str = f"{memory_usage_bytes / 1024:.2f} KB"
    else:
        memory_usage_str = f"{memory_usage_bytes / (1024 * 1024):.2f} MB"
        
    # Analyze columns
    columns_profile = []
    disguised_patterns = ["n/a", "unknown", "none", "-", "null", "unknown value", "na", "?", "missing", "nan", "nil"]
    
    for col in df.columns:
        series = df[col]
        missing_count = int(series.isna().sum())
        
        # Check for disguised nulls
        disguised_count = 0
        if pd.api.types.is_object_dtype(series):
            # Clean string comparison
            disguised_count = int(sum(1 for x in series.dropna() if str(x).strip().lower() in disguised_patterns))
            
        missing_pct = float(((missing_count + disguised_count) / num_rows) * 100) if num_rows > 0 else 0.0
        
        unique_vals = series.dropna().unique()
        num_unique = len(unique_vals)
        unique_pct = float((num_unique / num_rows) * 100) if num_rows > 0 else 0.0
        
        # Sample values
        sample_vals = [str(x) for x in unique_vals[:8]]
        
        # Basic type inference
        col_type = str(series.dtype)
        
        col_data = {
            "name": col,
            "type": col_type,
            "missing_count": missing_count,
            "disguised_nulls_count": disguised_count,
            "missing_pct": round(missing_pct, 2),
            "unique_count": num_unique,
            "unique_pct": round(unique_pct, 2),
            "sample_values": sample_vals,
            "stats": {}
        }
        
        # Check if it is a phone column and add validation metrics
        is_phone_col = any(x in col.lower() for x in ["phone", "mobile", "contact", "tel"])
        if is_phone_col:
            valid_count = int(sum(1 for x in series if is_valid_phone(x)))
            invalid_count = len(series) - valid_count
            col_data["phone_validation"] = {
                "valid": valid_count,
                "invalid": invalid_count
            }
        
        # Gather statistical metrics
        if pd.api.types.is_numeric_dtype(series):
            col_data["stats"] = {
                "mean": float(series.mean()) if not pd.isna(series.mean()) else None,
                "std": float(series.std()) if not pd.isna(series.std()) else None,
                "min": float(series.min()) if not pd.isna(series.min()) else None,
                "max": float(series.max()) if not pd.isna(series.max()) else None,
                "median": float(series.median()) if not pd.isna(series.median()) else None
            }
        else:
            mode_val = series.mode()
            top_val = str(mode_val.iloc[0]) if not mode_val.empty else None
            top_freq = int(series.value_counts().iloc[0]) if not series.empty and len(series.value_counts()) > 0 else 0
            col_data["stats"] = {
                "top": top_val,
                "frequency": top_freq
            }
            
        columns_profile.append(col_data)
        
    return {
        "num_rows": num_rows,
        "num_cols": num_cols,
        "memory_usage": memory_usage_str,
        "duplicate_rows": int(df.duplicated().sum()),
        "columns": columns_profile
    }
