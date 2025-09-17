import streamlit as st
import pandas as pd
import zipfile
import io
import os

# --------------------
# Helper for download filenames
# --------------------
def make_download_name(uploaded_file, chosen_file, ext, suffix="cleaned"):
    """Generate download filename based on uploaded or chosen file."""
    if uploaded_file is not None:
        if uploaded_file.name.endswith(".zip") and chosen_file:
            base = os.path.splitext(os.path.basename(chosen_file))[0]
        else:
            base = os.path.splitext(uploaded_file.name)[0]
    else:
        base = "data"
    return f"{base}_{suffix}.{ext}"


# --------------------
# Page config
# --------------------
st.set_page_config(page_title="Dataprep Studio", layout="wide")

# --------------------
# Custom CSS
# --------------------
st.markdown(
    """
    <style>
    div[data-baseweb="select"] > div {
        border: 2px solid #4CAF50;
        border-radius: 8px;
    }
    div[data-baseweb="select"]:hover > div {
        border: 2px solid #2196F3;
    }

    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        border: 2px solid #2196F3 !important;
        border-radius: 8px;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"]:hover > div {
        border: 2px solid #1E88E5 !important;
    }

    div[data-baseweb="tag"] {
        background-color: #2196F3 !important; 
        border-radius: 6px;
        padding: 2px 6px;
    }
    div[data-baseweb="tag"]:hover {
        background-color: #1976D2 !important;
    }

    div[data-baseweb="tag"] * {
        color: white !important;
        fill: white !important;
    }
    div[data-baseweb="tag"] svg {
        fill: white !important;
        stroke: white !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# --------------------
# Title & Description
# --------------------
st.title("Dataprep Studio")
st.write("Upload any tabular dataset (CSV, Excel, or ZIP) to explore, clean, filter, and download interactively.")

# --------------------
# 1. File upload
# --------------------
uploaded_file = st.file_uploader("Upload a CSV, Excel, or ZIP file", type=["csv", "xlsx", "zip"])

# --------------------
# Session State Init
# --------------------
for key, default in {
    "selected_file": None,
    "df": None,
    "original_df": None,
    "data_loaded": False,
    "history": [],
    "confirm_reset": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# Reset state if file removed
if uploaded_file is None:
    st.session_state.df = None
    st.session_state.selected_file = None
    st.session_state.data_loaded = False

# --------------------
# Handle uploaded file
# --------------------
if uploaded_file is not None:
    if uploaded_file.name.endswith(".zip"):
        with zipfile.ZipFile(uploaded_file, "r") as z:
            file_list = [f for f in z.namelist() if f.endswith((".csv", ".xlsx"))]

            if not file_list:
                st.error("❌ No CSV/Excel files found in the ZIP.")
            else:
                st.subheader("Choose a file to explore from the ZIP")
                chosen_file = st.selectbox("Select a dataset", file_list)

                if st.button("📂 Load Selected File"):
                    st.session_state.selected_file = chosen_file
                    with z.open(chosen_file) as f:
                        if chosen_file.endswith(".csv"):
                            st.session_state.df = pd.read_csv(f)
                        else:
                            st.session_state.df = pd.read_excel(f)
                    st.session_state.data_loaded = True
    else:
        if uploaded_file.name.endswith(".csv"):
            st.session_state.df = pd.read_csv(uploaded_file)
        else:
            st.session_state.df = pd.read_excel(uploaded_file)
        st.session_state.data_loaded = True

    if st.session_state.df is not None:
        st.session_state.df.columns = [
            c.strip().lower().replace(" ", "_") for c in st.session_state.df.columns
        ]
        if st.session_state.original_df is None:
            st.session_state.original_df = st.session_state.df.copy()

        st.success(
            f"✅ Loaded dataset with {st.session_state.df.shape[0]} rows "
            f"and {st.session_state.df.shape[1]} columns"
        )

# --------------------
# 2. Data Preview
# --------------------
if st.session_state.data_loaded and st.session_state.df is not None:
    st.subheader("📂 Data Preview (Raw, Editable)")

    n_rows = st.number_input(
        "Rows to display",
        min_value=5,
        max_value=len(st.session_state.df),
        value=min(50, len(st.session_state.df)),
        step=1
    )
    if st.checkbox("Show all rows", value=False):
        n_rows = len(st.session_state.df)

    edited_df = st.data_editor(
        st.session_state.df.head(n_rows),
        use_container_width=True,
        num_rows="dynamic"
    )

    if not edited_df.equals(st.session_state.df.head(n_rows)):
        st.session_state.history.append(st.session_state.df.copy())
        st.session_state.df.update(edited_df)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("↩️ Revert Last Edit"):
            if st.session_state.history:
                st.session_state.df = st.session_state.history.pop()
                st.success("Reverted to the previous step.")
            else:
                st.warning("⚠️ No previous edits to revert.")
    with col2:
        if st.button("🔄 Reset to Original"):
            st.session_state.confirm_reset = True

    if st.session_state.confirm_reset:
        st.warning("⚠️ Are you sure you want to reset? This cannot be undone.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("✅ Yes, Reset"):
                st.session_state.df = st.session_state.original_df.copy()
                st.session_state.history.clear()
                st.session_state.confirm_reset = False
                for key in list(st.session_state.keys()):
                    if key.startswith("filter_"):
                        del st.session_state[key]
                st.success("Dataset has been reset to the original upload.")
        with c2:
            if st.button("❌ No, Cancel"):
                st.session_state.confirm_reset = False
                st.info("Reset cancelled.")

    # --------------------
    # 3. Cleaned Data
    # --------------------
    st.subheader("🧹 Cleaned Data (Auto-processed)")
    cleaned_df = st.session_state.df.copy()
    cleaned_df = cleaned_df.drop_duplicates()
    cleaned_df = cleaned_df.dropna(thresh=int(0.5 * len(cleaned_df)), axis=1)

    for col in cleaned_df.columns:
        if cleaned_df[col].dtype in ["int64", "float64"]:
            cleaned_df[col] = cleaned_df[col].fillna(cleaned_df[col].median())
        else:
            cleaned_df[col] = cleaned_df[col].fillna(cleaned_df[col].mode()[0])

    cleaned_df.columns = [c.strip().lower().replace(" ", "_") for c in cleaned_df.columns]
    st.dataframe(cleaned_df.head(n_rows), use_container_width=True)

    # --------------------
    # 4. Filtered Data
    # --------------------
    st.subheader("🔍 Filtered Data (After Applying Filters)")
    st.sidebar.header("Filters")

    filters = {}
    # Categorical filters
    for col in cleaned_df.select_dtypes(include=["object", "category"]).columns:
        vals = cleaned_df[col].dropna().unique()
        filters[col] = st.sidebar.multiselect(
            f"Filter {col}", vals, default=vals, key=f"filter_{col}"
        )
    # Numeric filters
    for col in cleaned_df.select_dtypes(include=["int64", "float64"]).columns:
        min_val, max_val = float(cleaned_df[col].min()), float(cleaned_df[col].max())
        filters[col] = st.sidebar.slider(
            f"Filter {col}", min_val, max_val, (min_val, max_val), key=f"filter_{col}"
        )

    filtered_df = cleaned_df.copy()
    for col, vals in filters.items():
        if isinstance(vals, (list, tuple)) and len(vals) == 2 and isinstance(vals[0], (int, float)):
            filtered_df = filtered_df[(filtered_df[col] >= vals[0]) & (filtered_df[col] <= vals[1])]
        else:
            filtered_df = filtered_df[filtered_df[col].isin(vals)]

    st.dataframe(filtered_df.head(n_rows), use_container_width=True)

    # --------------------
    # 5. Download
    # --------------------
    st.subheader("Download Data")

    dataset_choice = st.radio("Choose dataset:", ["Cleaned Data", "Filtered Data"])
    file_type = st.selectbox("Format", ["CSV", "Excel"])
    download_df = cleaned_df if dataset_choice == "Cleaned Data" else filtered_df
    suffix = "cleaned" if dataset_choice == "Cleaned Data" else "filtered"

    if file_type == "CSV":
        st.download_button(
            label=f"📥 Download {dataset_choice} CSV",
            data=download_df.to_csv(index=False).encode("utf-8"),
            file_name=make_download_name(uploaded_file, st.session_state.selected_file, "csv", suffix),
            mime="text/csv",
        )
    else:
        buffer = io.BytesIO()
        download_df.to_excel(buffer, index=False, sheet_name="Sheet1")
        st.download_button(
            label=f"📥 Download {dataset_choice} Excel",
            data=buffer.getvalue(),
            file_name=make_download_name(uploaded_file, st.session_state.selected_file, "xlsx", suffix),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
