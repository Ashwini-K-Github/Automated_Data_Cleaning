import pandas as pd
from backend.cleaning.profiler import profile_dataset
from backend.cleaning.statistical import detect_anomalies

def validate_cleaning(df_original: pd.DataFrame, df_cleaned: pd.DataFrame) -> dict:
    """
    Module 7: Validate Clean Dataset
    Compares the original dataset stats with the cleaned dataset stats.
    """
    if df_original is None or df_cleaned is None:
        return {}
        
    # Generate profiles
    orig_profile = profile_dataset(df_original)
    clean_profile = profile_dataset(df_cleaned)
    
    # Generate anomalies
    orig_anoms = detect_anomalies(df_original)
    clean_anoms = detect_anomalies(df_cleaned)
    
    # Calculate original total missing (NaNs + Disguised Nulls)
    orig_missing = sum(col["missing_count"] + col.get("disguised_nulls_count", 0) for col in orig_profile["columns"])
    clean_missing = sum(col["missing_count"] + col.get("disguised_nulls_count", 0) for col in clean_profile["columns"])
    
    # Calculate outliers
    orig_outliers = sum(info["count"] for info in orig_anoms.get("outliers", {}).values())
    clean_outliers = sum(info["count"] for info in clean_anoms.get("outliers", {}).values())
    
    # Format comparison report
    comparison = {
        "rows": {
            "before": orig_profile["num_rows"],
            "after": clean_profile["num_rows"],
            "diff": clean_profile["num_rows"] - orig_profile["num_rows"]
        },
        "columns": {
            "before": orig_profile["num_cols"],
            "after": clean_profile["num_cols"],
            "diff": clean_profile["num_cols"] - orig_profile["num_cols"]
        },
        "missing_values": {
            "before": orig_missing,
            "after": clean_missing,
            "resolved": orig_missing - clean_missing
        },
        "duplicates": {
            "before": orig_profile["duplicate_rows"],
            "after": clean_profile["duplicate_rows"],
            "resolved": orig_profile["duplicate_rows"] - clean_profile["duplicate_rows"]
        },
        "outliers": {
            "before": orig_outliers,
            "after": clean_outliers,
            "resolved": orig_outliers - clean_outliers
        }
    }
    
    # Calculate Phone validation metrics (Before vs After)
    from backend.cleaning.profiler import is_valid_phone
    phone_cols = [col for col in df_original.columns if any(x in col.lower() for x in ["phone", "mobile", "contact", "tel"])]
    
    phone_before_valid = 0
    phone_before_invalid = 0
    phone_after_valid = 0
    phone_after_invalid = 0
    
    for col in phone_cols:
        phone_before_valid += int(sum(1 for x in df_original[col] if is_valid_phone(x)))
        phone_before_invalid += len(df_original[col]) - int(sum(1 for x in df_original[col] if is_valid_phone(x)))
        
        if col in df_cleaned.columns:
            phone_after_valid += int(sum(1 for x in df_cleaned[col] if is_valid_phone(x)))
            phone_after_invalid += len(df_cleaned[col]) - int(sum(1 for x in df_cleaned[col] if is_valid_phone(x)))
            
    comparison["phone_validation"] = {
        "before": {
            "valid": phone_before_valid,
            "invalid": phone_before_invalid
        },
        "after": {
            "valid": phone_after_valid,
            "invalid": phone_after_invalid
        },
        "has_phone": len(phone_cols) > 0
    }
    
    # Detailed column status: which ones are fully clean now?
    column_audit = {}
    for col in df_cleaned.columns:
        col_missing = clean_anoms["missing_values"].get(col, {}).get("count", 0)
        col_outliers = clean_anoms["outliers"].get(col, {}).get("count", 0)
        col_casing = len(clean_anoms["casing_inconsistencies"].get(col, {}))
        
        is_clean = (col_missing == 0) and (col_outliers == 0) and (col_casing == 0)
        column_audit[col] = {
            "missing_values": col_missing,
            "outliers": col_outliers,
            "casing_inconsistencies": col_casing,
            "is_clean": is_clean
        }
        
    return {
        "comparison": comparison,
        "column_audit": column_audit,
        "clean_profile": clean_profile,
        "clean_anomalies": clean_anoms
    }
