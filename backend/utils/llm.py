import os
import json
import re
import pandas as pd
import numpy as np

def call_llm_api(provider: str, api_key: str, system_prompt: str, user_prompt: str, df_context: pd.DataFrame = None) -> dict:
    """
    Interfaces with OpenAI, Anthropic, or a Local Mock to process cleaning requests.
    Returns a structured dictionary matching the recommendation schema.
    """
    
    # Clean provider string
    p_lower = provider.lower()
    
    # Use Mock if explicitly selected or if API keys are missing
    if "mock" in p_lower or not api_key:
        return _generate_mock_recommendations(df_context)
        
    try:
        if "openai" in p_lower:
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
            
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            return json.loads(response.choices[0].message.content)
            
        elif "anthropic" in p_lower:
            from anthropic import Anthropic
            client = Anthropic(api_key=api_key)
            
            response = client.messages.create(
                model="claude-3-5-sonnet-20240620",
                max_tokens=4000,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1
            )
            content = response.content[0].text
            # Extract JSON if Anthropic wrapped it in markdown codeblocks
            json_match = re.search(r"```json\s*([\s\S]*?)\s*```", content)
            if json_match:
                content = json_match.group(1)
            return json.loads(content)
            
        else:
            return _generate_mock_recommendations(df_context)
            
    except Exception as e:
        print(f"Error calling LLM provider {provider}: {str(e)}")
        # Fall back to mock recommendations on error so that the app continues to function
        fallback = _generate_mock_recommendations(df_context)
        fallback["explanation"] = f"Failed to call {provider} API (Error: {str(e)}). Active fallback to simulated recommendations."
        return fallback

def _generate_mock_recommendations(df: pd.DataFrame) -> dict:
    """
    Generates high-fidelity, dynamic cleaning recommendations by analyzing 
    the column names and values of the DataFrame.
    """
    recommendations = {
        "columns": [],
        "drop_duplicates": False,
        "explanation": "Completed statistical profiling and semantic mock analysis. Generated optimal heuristics-based corrections."
    }
    
    if df is None:
        return recommendations
        
    # Check duplicate rows
    if df.duplicated().sum() > 0:
        recommendations["drop_duplicates"] = True
        
    # Standard words representing null
    disguised_null_patterns = ["n/a", "unknown", "none", "-", "null", "unknown value", "na", "?", "missing", "nan", "nil"]
    
    for col in df.columns:
        series = df[col]
        series_clean = series.dropna()
        col_type = str(series.dtype)
        
        rec = {
            "column": col,
            "type_cast": None,
            "disguised_nulls": [],
            "value_mappings": {},
            "imputation_strategy": None,
            "imputation_value": None,
            "outlier_strategy": None,
            "explanation": f"Statistical review of column '{col}' is complete. No semantic issues detected."
        }
        
        # 1. Look for disguised nulls in object/string columns
        if pd.api.types.is_object_dtype(series):
            unique_vals = [str(v).strip() for v in series_clean.unique()]
            found_nulls = []
            for val in unique_vals:
                if val.lower() in disguised_null_patterns:
                    found_nulls.append(val)
            if found_nulls:
                rec["disguised_nulls"] = found_nulls
                rec["explanation"] = f"Detected {len(found_nulls)} disguised missing value formats (e.g. {found_nulls[:2]}). Recommended mapping to true database Nulls."
                
        # 2. Look for value mappings (typos, casing inconsistencies, abbreviations)
        if pd.api.types.is_object_dtype(series):
            unique_vals = [str(v).strip() for v in series_clean.unique() if str(v).strip().lower() not in disguised_null_patterns]
            mappings = {}
            
            # Case normalization / stripping white space / spelling heuristics
            normalized_map = {}
            for v in unique_vals:
                norm = v.lower()
                
                # Check for common values: e.g. Gender
                if col.lower() in ["gender", "sex"]:
                    if norm in ["m", "male"]:
                        normalized_map[v] = "Male"
                    elif norm in ["f", "female"]:
                        normalized_map[v] = "Female"
                    elif norm in ["o", "other"]:
                        normalized_map[v] = "Other"
                # Check for common values: e.g. State
                elif col.lower() in ["state", "province"]:
                    if norm in ["ny", "new york", "newyork"]:
                        normalized_map[v] = "New York"
                    elif norm in ["ca", "california", "calif"]:
                        normalized_map[v] = "California"
                    elif norm in ["tx", "texas"]:
                        normalized_map[v] = "Texas"
                # Check for typo patterns in general string columns
                else:
                    # Clean repeated characters (e.g., 'cofffee' -> 'coffee')
                    cleaned = re.sub(r'(.)\1{2,}', r'\1\1', v) # reduce 3+ repeated chars to 2
                    # standard cleaning casing: capitalize words
                    standard = v.title()
                    if standard != v:
                        normalized_map[v] = standard
                        
            # Keep only actual changes
            for k, val in normalized_map.items():
                if k != val:
                    mappings[k] = val
                    
            if mappings:
                rec["value_mappings"] = mappings
                rec["explanation"] = f"Identified inconsistent category representations. Recommended mapping them to standardized values."

        # 3. Missing Value Imputation
        missing_count = series.isna().sum()
        # If we have disguised nulls, they will also become missing values, count them
        total_missing = missing_count + len([v for v in series if str(v).strip().lower() in disguised_null_patterns])
        
        if total_missing > 0:
            if pd.api.types.is_numeric_dtype(series):
                # Check if it looks like an ID
                if "id" in col.lower() or series_clean.nunique() == len(series_clean):
                    rec["imputation_strategy"] = "drop"
                    rec["explanation"] = f"Column '{col}' is a key identifier with missing values. Recommended dropping rows with missing IDs."
                else:
                    # Skewed? Use median, else mean
                    median_val = float(series_clean.median()) if not series_clean.empty else 0.0
                    rec["imputation_strategy"] = "median"
                    rec["imputation_value"] = median_val
                    rec["explanation"] = f"Found missing values in numeric column. Recommended median imputation ({median_val}) to mitigate skewness."
            else:
                # Categorical
                mode_series = series_clean.mode()
                mode_val = str(mode_series.iloc[0]) if not mode_series.empty else "Unknown"
                rec["imputation_strategy"] = "mode"
                rec["imputation_value"] = mode_val
                rec["explanation"] = f"Found missing values in categorical column. Recommended mode imputation ('{mode_val}') to preserve column distribution."

        # 4. Outliers
        if pd.api.types.is_numeric_dtype(series) and not series_clean.empty:
            q1 = series_clean.quantile(0.25)
            q3 = series_clean.quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            outliers = series_clean[(series_clean < lower) | (series_clean > upper)]
            
            if len(outliers) > 0:
                # If they are positive only and we have huge values (e.g. salary outlier)
                rec["outlier_strategy"] = "clip"
                rec["explanation"] = f"Detected {len(outliers)} numeric outliers beyond IQR bounds [{lower:.1f}, {upper:.1f}]. Recommended clipping to bounds."

        # 5. Type Casting Check
        # If object column consists entirely of numeric characters (excluding nulls)
        if pd.api.types.is_object_dtype(series) and not series_clean.empty:
            # check if numbers
            all_numeric = True
            for val in series_clean:
                try:
                    float(str(val))
                except ValueError:
                    all_numeric = False
                    break
            if all_numeric:
                # Check if float or int
                all_int = True
                for val in series_clean:
                    try:
                        f = float(str(val))
                        if not f.is_integer():
                            all_int = False
                            break
                    except ValueError:
                        all_int = False
                        break
                rec["type_cast"] = "int" if all_int else "float"
                rec["explanation"] = f"Detected numeric entries stored as text. Recommended casting to {rec['type_cast']} to enable numerical analyses."
            # Check if Date
            else:
                date_matches = 0
                for val in series_clean.iloc[:10]:
                    # Match YYYY-MM-DD or MM/DD/YYYY or DD-MM-YYYY
                    if re.match(r'^\d{4}[-/]\d{2}[-/]\d{2}$', str(val)) or re.match(r'^\d{2}[-/]\d{2}[-/]\d{4}$', str(val)):
                        date_matches += 1
                if date_matches >= min(len(series_clean), 5):
                    rec["type_cast"] = "datetime"
                    rec["explanation"] = f"Detected date-formatted strings. Recommended parsing to datetime for proper chronologic operations."

        # Add to columns if there's any active suggestion, or if it is just logged
        if rec["type_cast"] or rec["disguised_nulls"] or rec["value_mappings"] or rec["imputation_strategy"] or rec["outlier_strategy"]:
            recommendations["columns"].append(rec)
            
    return recommendations
