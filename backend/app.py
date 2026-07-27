import os
import io
import json
import pandas as pd
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional

# Import local backend modules
from backend.config import SESSION, LLM_PROVIDERS
from backend.cleaning.profiler import profile_dataset
from backend.cleaning.statistical import detect_anomalies
from backend.cleaning.recommender import generate_recommendations
from backend.cleaning.engine import apply_cleaning_recommendations
from backend.cleaning.validator import validate_cleaning
from backend.report_generator import generate_pdf_report

app = FastAPI(title="Automated Data Cleaning & Preprocessing API")

# Add CORS Middleware to support local developments
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class AnalyzeRequest(BaseModel):
    provider: str
    api_key: Optional[str] = None

class CleanRequest(BaseModel):
    active_cols: Optional[List[str]] = None

@app.get("/api/providers")
def get_providers():
    """Returns list of supported LLM Providers."""
    return {
        "providers": LLM_PROVIDERS,
        "env_openai": bool(os.getenv("OPENAI_API_KEY")),
        "env_anthropic": bool(os.getenv("ANTHROPIC_API_KEY"))
    }

@app.post("/api/upload")
async def upload_dataset(file: UploadFile = File(...)):
    """
    Module 1: Upload Dataset
    Reads uploaded CSV/Excel file, profiles it, and returns initial metrics.
    """
    contents = await file.read()
    filename = file.filename.lower()
    
    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(contents))
        elif filename.endswith((".xls", ".xlsx")):
            df = pd.read_excel(io.BytesIO(contents))
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Please upload CSV or Excel.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading file: {str(e)}")
        
    # Store in session state
    SESSION["df"] = df
    SESSION["cleaned_df"] = None
    SESSION["suggestions"] = []
    SESSION["history"] = []
    SESSION["filename"] = file.filename
    
    # Module 2 & 3: Run Profiling and Statistical Anomaly Detection
    try:
        profile = profile_dataset(df)
        anomalies = detect_anomalies(df)
        
        SESSION["profiling"] = profile
        SESSION["anomalies"] = anomalies
        
        # Prepare top 10 preview rows
        # Handle nan values for JSON conversion
        preview_df = df.head(10).replace({pd.NA: None, float('nan'): None})
        preview_data = preview_df.to_dict(orient="records")
        
        return {
            "success": True,
            "filename": file.filename,
            "profile": profile,
            "anomalies": anomalies,
            "preview": preview_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error profiling dataset: {str(e)}")

@app.post("/api/analyze")
def analyze_dataset(request: AnalyzeRequest):
    """
    Module 4 & 5: LLM Semantic Analysis & Recommendations
    Performs LLM query (or Mock fallback) and returns structured suggestions.
    """
    df = SESSION.get("df")
    if df is None:
        raise HTTPException(status_code=400, detail="No dataset uploaded. Please upload a dataset first.")
        
    profile = SESSION.get("profiling")
    anomalies = SESSION.get("anomalies")
    
    api_key = request.api_key
    if not api_key:
        if "openai" in request.provider.lower():
            api_key = os.getenv("OPENAI_API_KEY")
        elif "anthropic" in request.provider.lower():
            api_key = os.getenv("ANTHROPIC_API_KEY")
            
    try:
        recommendations, system_prompt, user_prompt = generate_recommendations(df, profile, anomalies, request.provider, api_key)
        SESSION["suggestions"] = recommendations
        SESSION["system_prompt"] = system_prompt
        SESSION["user_prompt"] = user_prompt
        
        return {
            "success": True,
            "recommendations": recommendations,
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM Recommendation Error: {str(e)}")

@app.post("/api/clean")
def clean_dataset(request: CleanRequest):
    """
    Module 6: Automatic Data Cleaning Execution
    Executes Pandas operations based on recommendations and returns history log.
    """
    df = SESSION.get("df")
    if df is None:
        raise HTTPException(status_code=400, detail="No dataset uploaded.")
        
    suggestions = SESSION.get("suggestions")
    if not suggestions:
        raise HTTPException(status_code=400, detail="No recommendations found. Please run analysis first.")
        
    try:
        cleaned_df, history = apply_cleaning_recommendations(df, suggestions, request.active_cols)
        SESSION["cleaned_df"] = cleaned_df
        SESSION["history"] = history
        
        # Preview cleaned data
        preview_df = cleaned_df.head(10).replace({pd.NA: None, float('nan'): None})
        preview_data = preview_df.to_dict(orient="records")
        
        return {
            "success": True,
            "history": history,
            "preview": preview_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error executing cleaning: {str(e)}")

@app.get("/api/validate")
def validate_dataset():
    """
    Module 7: Validate Clean Dataset
    Compares metrics before and after cleaning.
    """
    df = SESSION.get("df")
    cleaned_df = SESSION.get("cleaned_df")
    
    if df is None or cleaned_df is None:
        raise HTTPException(status_code=400, detail="Ensure dataset is uploaded and cleaning is applied.")
        
    try:
        validation_report = validate_cleaning(df, cleaned_df)
        return {
            "success": True,
            "validation": validation_report
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation Error: {str(e)}")

def create_styled_xlsx(df: pd.DataFrame) -> io.BytesIO:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Cleaned Dataset"
    
    # Ensure grid lines are visible
    ws.views.sheetView[0].showGridLines = True
    
    # Header styling (Sleek Slate Dark grey theme matching our academic template)
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    
    # Data row styling
    data_font = Font(name="Calibri", size=11, color="000000")
    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )
    
    # Write headers
    headers = list(df.columns)
    ws.append(headers)
    ws.row_dimensions[1].height = 28
    
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_align
        cell.border = thin_border
        
    # Write data rows
    phone_cols = [i for i, col in enumerate(headers) if any(x in col.lower() for x in ["phone", "mobile", "contact", "tel", "zip"])]
    date_cols = [i for i, col in enumerate(headers) if "date" in col.lower() or "admission" in col.lower() or "enrollment" in col.lower()]
    
    for row_idx, row in enumerate(df.itertuples(index=False), start=2):
        ws.row_dimensions[row_idx].height = 20
        for col_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=row_idx, column=col_idx)
            
            # Format phone numbers as text to prevent scientific notation in Excel
            if (col_idx - 1) in phone_cols:
                cell.value = str(val) if pd.notna(val) else ""
                cell.number_format = '@'  # Text format
                cell.alignment = Alignment(horizontal="left", vertical="center")
            else:
                cell.value = val if pd.notna(val) else ""
                if (col_idx - 1) in date_cols:
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                elif isinstance(val, (int, float)):
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center")
                    
            cell.font = data_font
            cell.border = thin_border

    # Enable auto-filter
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(df) + 1}"

    # Auto-adjust column widths based on maximum string length
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or '')
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer

@app.get("/api/export")
def export_dataset(format: str = "csv"):
    """
    Module 8: Export Clean Dataset
    Sends back the cleaned pandas DataFrame as a downloadable CSV, Excel, or ODS.
    """
    cleaned_df = SESSION.get("cleaned_df")
    if cleaned_df is None:
        # Fall back to original if cleaning wasn't run
        cleaned_df = SESSION.get("df")
        
    if cleaned_df is None:
        raise HTTPException(status_code=400, detail="No dataset found to export.")
        
    # Replace NaN values with empty string/None for clean Excel/ODS export if needed
    export_df = cleaned_df.copy()
    
    # 1. Standardize phone and dates inside the dataframe itself so ALL exports (CSV/ODS/Excel) match
    for col in export_df.columns:
        if any(x in col.lower() for x in ["phone", "mobile", "contact", "tel", "zip"]):
            def fmt_phone(val):
                if pd.isna(val) or str(val).strip() == "" or str(val).lower() == "nan":
                    return ""
                v_str = str(val).strip()
                if v_str.endswith(".0"):
                    v_str = v_str[:-2]
                if "e+" in v_str.lower():
                    try:
                        v_str = str(int(float(val)))
                    except:
                        pass
                return v_str
            export_df[col] = export_df[col].apply(fmt_phone)
            
        if any(x in col.lower() for x in ["date", "admission", "enrollment"]):
            def fmt_date(val):
                if pd.isna(val) or str(val).strip() == "" or str(val).lower() == "nan":
                    return ""
                val_str = str(val).strip()
                # Try common formats first
                for fmt in ('%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d', '%Y/%m/%d', '%m-%d-%Y', '%m/%d/%Y'):
                    try:
                        import datetime
                        parsed_dt = datetime.datetime.strptime(val_str, fmt)
                        return parsed_dt.strftime('%Y-%m-%d')
                    except ValueError:
                        continue
                # Try general pandas dayfirst=True parsing
                try:
                    parsed = pd.to_datetime(val_str, errors='coerce', dayfirst=True)
                    if pd.notna(parsed):
                        return parsed.strftime('%Y-%m-%d')
                except:
                    pass
                return val_str
            export_df[col] = export_df[col].apply(fmt_date)
            
    try:
        if format == "xlsx":
            buffer = create_styled_xlsx(export_df)
            response = StreamingResponse(
                buffer,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            response.headers["Content-Disposition"] = "attachment; filename=cleaned_dataset.xlsx"
            return response
            
        elif format == "ods":
            buffer = io.BytesIO()
            # Save to ODS using df.to_excel with odf engine
            export_df.to_excel(buffer, index=False, engine="odf")
            buffer.seek(0)
            response = StreamingResponse(
                buffer,
                media_type="application/vnd.oasis.opendocument.spreadsheet"
            )
            response.headers["Content-Disposition"] = "attachment; filename=cleaned_dataset.ods"
            return response
            
        else: # Default is CSV
            stream = io.StringIO()
            # Ensure we write empty values correctly
            export_df.to_csv(stream, index=False)
            response = StreamingResponse(
                iter([stream.getvalue()]),
                media_type="text/csv"
            )
            response.headers["Content-Disposition"] = "attachment; filename=cleaned_dataset.csv"
            return response
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export Error: {str(e)}")

@app.get("/api/report")
def get_cleaning_report():
    """
    Returns a professionally formatted ReportLab PDF report summarizing statistical quality issues,
    cleaning transformations applied, quality scores before vs after, and validation conclusion.
    """
    df = SESSION.get("df")
    cleaned_df = SESSION.get("cleaned_df")
    
    if df is None or cleaned_df is None:
        raise HTTPException(status_code=400, detail="Ensure dataset is uploaded and cleaning is applied.")
        
    try:
        original_profile = SESSION.get("profiling")
        original_anomalies = SESSION.get("anomalies")
        history = SESSION.get("history", [])
        validation_report = validate_cleaning(df, cleaned_df)
        filename = SESSION.get("filename", "dataset.csv")
        
        # Generate the ReportLab PDF bytes
        pdf_bytes = generate_pdf_report(filename, original_profile, original_anomalies, history, validation_report)
        
        response = StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf"
        )
        response.headers["Content-Disposition"] = "attachment; filename=cleaning_report.pdf"
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating PDF report: {str(e)}")

# Mount frontend files at project root
# Ensure frontend directory exists before running
os.makedirs("frontend", exist_ok=True)
app.mount("/", StaticFiles(directory="frontend", html=True), name="static")
