import pandas as pd

REQUIRED_COLUMNS = ["review_text"]
OPTIONAL_COLUMNS = ["review_id", "product", "review_date", "rating", "customer_id"]


def load_csv(uploaded_file) -> tuple[pd.DataFrame | None, str | None]:
    """Read an uploaded CSV file safely with UTF-8 / Latin-1 fallback."""
    try:
        df = pd.read_csv(uploaded_file, encoding="utf-8")
    except UnicodeDecodeError:
        uploaded_file.seek(0)
        try:
            df = pd.read_csv(uploaded_file, encoding="latin-1")
        except Exception as e:
            return None, f"Could not read CSV file: {e}"
    except Exception as e:
        return None, f"Invalid CSV file: {e}"

    if df.empty:
        return None, "The uploaded CSV file is empty."

    return df, None


def validate_dataframe(df: pd.DataFrame) -> tuple[bool, list[str], dict]:
    """Validate required columns and return a summary report."""
    errors = []

    missing_required = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_required:
        errors.append(
            f"Missing required column(s): {', '.join(missing_required)}. "
            "Your CSV must include a 'review_text' column."
        )

    present_optional = [col for col in OPTIONAL_COLUMNS if col in df.columns]
    missing_values = df.isna().sum().to_dict()

    report = {
        "row_count": len(df),
        "column_count": len(df.columns),
        "present_optional_columns": present_optional,
        "missing_values": missing_values,
    }

    return len(errors) == 0, errors, report