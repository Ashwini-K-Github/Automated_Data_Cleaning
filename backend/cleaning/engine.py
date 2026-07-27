import pandas as pd
import numpy as np

def apply_cleaning_recommendations(df: pd.DataFrame, recommendations: dict, active_cols: list = None) -> tuple:
    """
    Module 6: Automatic Data Cleaning
    Applies the selected recommendations to the DataFrame using Pandas.
    Returns: (cleaned_df, history_log)
    """
    if df is None:
        return None, []
        
    cleaned_df = df.copy()
    history = []
    
    # Filter columns to clean based on client selection
    cols_to_clean = recommendations.get("columns", [])
    if active_cols is not None:
        cols_to_clean = [c for c in cols_to_clean if c["column"] in active_cols]
        
    # 0. Special Normalizations (Email casing, whitespace, and Department mappings)
    for col_rec in cols_to_clean:
        col = col_rec["column"]
        if col in cleaned_df.columns:
            # A. Email Normalization
            if "email" in col.lower() and pd.api.types.is_object_dtype(cleaned_df[col]):
                # Lowercase and strip white space
                cleaned_df[col] = cleaned_df[col].apply(lambda x: str(x).strip().lower() if pd.notna(x) else x)
                history.append({
                    "column": col,
                    "action": "Email Normalization",
                    "details": "Normalized email addresses to lowercase and stripped trailing whitespaces",
                    "code": f"cleaned_df['{col}'] = cleaned_df['{col}'].astype(str).str.strip().str.lower()"
                })
            
            # B. Department Mapping (CSE, Comp Sci, CS -> Computer Science)
            if col.lower() in ["department", "dept", "course"] and pd.api.types.is_object_dtype(cleaned_df[col]):
                dept_map = {
                    "cse": "Computer Science", "cs": "Computer Science", 
                    "comp sci": "Computer Science", "computer science": "Computer Science",
                    "ece": "Electrical Engineering", "elec": "Electrical Engineering",
                    "mech": "Mechanical Engineering", "mechanical": "Mechanical Engineering"
                }
                mapped_vals = {}
                for val in cleaned_df[col].dropna().unique():
                    norm = str(val).strip().lower()
                    if norm in dept_map and str(val) != dept_map[norm]:
                        mapped_vals[str(val)] = dept_map[norm]
                if mapped_vals:
                    cleaned_df[col] = cleaned_df[col].replace(mapped_vals)
                    history.append({
                        "column": col,
                        "action": "Department Mapping",
                        "details": f"Standardized academic department variations: {mapped_vals}",
                        "code": f"cleaned_df['{col}'] = cleaned_df['{col}'].replace({mapped_vals})"
                    })
                    
            # C. Phone Number Normalization
            if any(x in col.lower() for x in ["phone", "mobile", "contact", "tel"]):
                def clean_phone_val(val):
                    if pd.isna(val) or str(val).strip() == "" or str(val).lower() in ["nan", "none", "unknown", "n/a", "na", "-", "?", "missing"]:
                        return np.nan
                    v_str = str(val).strip()
                    if v_str.endswith(".0"):
                        v_str = v_str[:-2]
                    if "e+" in v_str.lower():
                        try:
                            v_str = str(int(float(val)))
                        except:
                            pass
                    
                    # Validate: must contain exactly 10 digits
                    from backend.cleaning.profiler import is_valid_phone
                    if is_valid_phone(v_str):
                        return v_str
                    else:
                        return np.nan
                
                cleaned_df[col] = cleaned_df[col].apply(clean_phone_val)
                history.append({
                    "column": col,
                    "action": "Phone Number Validation",
                    "details": "Flagged invalid phone numbers as NaN and standardized valid ones to 10 digits",
                    "code": f"cleaned_df['{col}'] = cleaned_df['{col}'].apply(lambda x: x if is_valid_phone(x) else np.nan)"
                })

            # D. Date Standardization (mixed format -> YYYY-MM-DD)
            if any(x in col.lower() for x in ["date", "admission", "enrollment"]):
                try:
                    # Parse using dayfirst=True first
                    parsed_dates = pd.to_datetime(cleaned_df[col], errors='coerce', dayfirst=True)
                    # If any failed, fill with dayfirst=False parsing
                    parsed_fallback = pd.to_datetime(cleaned_df[col], errors='coerce', dayfirst=False)
                    parsed_dates = parsed_dates.fillna(parsed_fallback)
                    
                    formatted_dates = parsed_dates.dt.strftime('%Y-%m-%d')
                    cleaned_df[col] = cleaned_df[col].where(parsed_dates.isna(), formatted_dates)
                    history.append({
                        "column": col,
                        "action": "Date Standardizing",
                        "details": "Parsed and standardized mixed date layouts to YYYY-MM-DD format",
                        "code": f"cleaned_df['{col}'] = pd.to_datetime(cleaned_df['{col}'], errors='coerce', dayfirst=True).dt.strftime('%Y-%m-%d')"
                    })
                except Exception as date_err:
                    pass

    # 1. Handle Disguised Nulls first
    for col_rec in cols_to_clean:
        col = col_rec["column"]
        null_vals = col_rec.get("disguised_nulls", [])
        if null_vals and col in cleaned_df.columns:
            # Generate code trail
            code_str = f"cleaned_df['{col}'] = cleaned_df['{col}'].replace({null_vals}, np.nan)"
            
            # Apply transformation
            cleaned_df[col] = cleaned_df[col].replace(null_vals, np.nan)
            
            history.append({
                "column": col,
                "action": "Standardized Disguised Nulls",
                "details": f"Mapped values {null_vals} to NaN",
                "code": code_str
            })

    # 2. Value Mappings (semantic standardization)
    for col_rec in cols_to_clean:
        col = col_rec["column"]
        mappings = col_rec.get("value_mappings", {})
        if mappings and col in cleaned_df.columns:
            # Exclude keys that have already been handled by special normalization or other maps
            actual_mappings = {k: v for k, v in mappings.items() if cleaned_df[col].isin([k]).any()}
            if actual_mappings:
                code_str = f"cleaned_df['{col}'] = cleaned_df['{col}'].replace({dict(actual_mappings)})"
                cleaned_df[col] = cleaned_df[col].replace(actual_mappings)
                history.append({
                    "column": col,
                    "action": "Semantic Value Mapping",
                    "details": f"Standardized inconsistent values: {actual_mappings}",
                    "code": code_str
                })

    # 3. Type Casting
    for col_rec in cols_to_clean:
        col = col_rec["column"]
        target_type = col_rec.get("type_cast")
        if target_type and col in cleaned_df.columns:
            try:
                if target_type == "int":
                    code_str = f"cleaned_df['{col}'] = pd.to_numeric(cleaned_df['{col}']).round().astype('Int64')"
                    cleaned_df[col] = pd.to_numeric(cleaned_df[col], errors='coerce').round().astype('Int64')
                elif target_type == "float":
                    code_str = f"cleaned_df['{col}'] = pd.to_numeric(cleaned_df['{col}'], errors='coerce')"
                    cleaned_df[col] = pd.to_numeric(cleaned_df[col], errors='coerce')
                elif target_type == "datetime":
                    code_str = f"cleaned_df['{col}'] = pd.to_datetime(cleaned_df['{col}'], errors='coerce').dt.strftime('%Y-%m-%d')"
                    # Handle robust mixed date formats parsing
                    parsed_dates = pd.to_datetime(cleaned_df[col], errors='coerce', dayfirst=False)
                    cleaned_df[col] = parsed_dates.dt.strftime('%Y-%m-%d')
                elif target_type == "bool":
                    # map common truthy values
                    code_str = f"cleaned_df['{col}'] = cleaned_df['{col}'].map({{ 'Yes': True, 'No': False, '1': True, '0': False, True: True, False: False }})"
                    cleaned_df[col] = cleaned_df[col].map({
                        'Yes': True, 'Y': True, '1': True, 'true': True, 'True': True, 1: True, True: True,
                        'No': False, 'N': False, '0': False, 'false': False, 'False': False, 0: False, False: False
                    })
                elif target_type == "str":
                    code_str = f"cleaned_df['{col}'] = cleaned_df['{col}'].astype(str)"
                    cleaned_df[col] = cleaned_df[col].astype(str)
                else:
                    continue
                    
                history.append({
                    "column": col,
                    "action": "Casted Data Type",
                    "details": f"Converted values to '{target_type}' and normalized layouts",
                    "code": code_str
                })
            except Exception as e:
                history.append({
                    "column": col,
                    "action": "Casted Data Type (FAILED)",
                    "details": f"Error casting to {target_type}: {str(e)}",
                    "code": f"# Failed: {str(e)}"
                })

    # 4. Outliers Handling
    for col_rec in cols_to_clean:
        col = col_rec["column"]
        outlier_strategy = col_rec.get("outlier_strategy")
        if outlier_strategy and col in cleaned_df.columns and pd.api.types.is_numeric_dtype(cleaned_df[col]):
            series = cleaned_df[col].dropna()
            if len(series) > 0:
                q1 = series.quantile(0.25)
                q3 = series.quantile(0.75)
                iqr = q3 - q1
                lower_bound = q1 - 1.5 * iqr
                upper_bound = q3 + 1.5 * iqr
                
                if outlier_strategy == "clip":
                    code_str = f"cleaned_df['{col}'] = cleaned_df['{col}'].clip(lower={lower_bound:.2f}, upper={upper_bound:.2f})"
                    cleaned_df[col] = cleaned_df[col].clip(lower=lower_bound, upper=upper_bound)
                    details = f"Clipped outliers beyond IQR bounds [{lower_bound:.1f}, {upper_bound:.1f}]"
                elif outlier_strategy == "remove":
                    code_str = f"cleaned_df = cleaned_df[(cleaned_df['{col}'] >= {lower_bound:.2f}) & (cleaned_df['{col}'] <= {upper_bound:.2f}) | cleaned_df['{col}'].isna()]"
                    # Keep missing values but drop outliers
                    cleaned_df = cleaned_df[(cleaned_df[col] >= lower_bound) & (cleaned_df[col] <= upper_bound) | cleaned_df[col].isna()]
                    details = f"Removed rows with outliers beyond IQR bounds [{lower_bound:.1f}, {upper_bound:.1f}]"
                else:
                    continue
                    
                history.append({
                    "column": col,
                    "action": "Handled Outliers",
                    "details": details,
                    "code": code_str
                })

    # 5. Missing Value Imputation
    for col_rec in cols_to_clean:
        col = col_rec["column"]
        strategy = col_rec.get("imputation_strategy")
        imp_val = col_rec.get("imputation_value")
        
        # Skip phone columns from imputation to preserve identifier integrity
        if any(x in col.lower() for x in ["phone", "mobile", "contact", "tel"]):
            continue
            
        if strategy and col in cleaned_df.columns:
            if strategy == "median":
                val = float(cleaned_df[col].median()) if imp_val is None else imp_val
                code_str = f"cleaned_df['{col}'] = cleaned_df['{col}'].fillna({val})"
                cleaned_df[col] = cleaned_df[col].fillna(val)
                details = f"Filled missing values with column median ({val})"
            elif strategy == "mean":
                val = float(cleaned_df[col].mean()) if imp_val is None else imp_val
                code_str = f"cleaned_df['{col}'] = cleaned_df['{col}'].fillna({val:.4f})"
                cleaned_df[col] = cleaned_df[col].fillna(val)
                details = f"Filled missing values with column mean ({val:.2f})"
            elif strategy == "mode":
                # Find mode
                mode_series = cleaned_df[col].mode()
                val = mode_series.iloc[0] if not mode_series.empty else "Unknown"
                val = imp_val if imp_val is not None else val
                
                # Check formatting for replacement
                val_repr = f"'{val}'" if isinstance(val, str) else str(val)
                code_str = f"cleaned_df['{col}'] = cleaned_df['{col}'].fillna({val_repr})"
                cleaned_df[col] = cleaned_df[col].fillna(val)
                details = f"Filled missing values with column mode ({val_repr})"
            elif strategy == "constant":
                val = imp_val if imp_val is not None else "Missing"
                val_repr = f"'{val}'" if isinstance(val, str) else str(val)
                code_str = f"cleaned_df['{col}'] = cleaned_df['{col}'].fillna({val_repr})"
                cleaned_df[col] = cleaned_df[col].fillna(val)
                details = f"Filled missing values with constant placeholder: {val_repr}"
            elif strategy == "drop":
                code_str = f"cleaned_df = cleaned_df.dropna(subset=['{col}'])"
                cleaned_df = cleaned_df.dropna(subset=[col])
                details = f"Dropped rows with missing values in column '{col}'"
            else:
                continue
                
            history.append({
                "column": col,
                "action": "Imputed Missing Values",
                "details": details,
                "code": code_str
            })

    # 6. Deduplication
    if recommendations.get("drop_duplicates", False):
        dup_count = cleaned_df.duplicated().sum()
        if dup_count > 0:
            code_str = "cleaned_df = cleaned_df.drop_duplicates()"
            cleaned_df = cleaned_df.drop_duplicates()
            history.append({
                "column": "ALL",
                "action": "Deduplicated Dataset",
                "details": f"Removed {dup_count} duplicate rows",
                "code": code_str
            })
            
    # Reset index after manipulations
    cleaned_df = cleaned_df.reset_index(drop=True)
    
    return cleaned_df, history
