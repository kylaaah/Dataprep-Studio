import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import zipfile
from sklearn.impute import SimpleImputer
from imblearn.over_sampling import SMOTE
from sklearn.decomposition import PCA

# -----------------------------
# Helper Functions
# -----------------------------

@st.cache_data
def load_data(uploaded_file):
    return pd.read_csv(uploaded_file)

def download_button(df, filename="cleaned_data.csv"):
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Cleaned Dataset",
        data=csv,
        file_name=filename,
        mime="text/csv"
    )

def show_missing_data():
    df = st.session_state.clean_df
    st.subheader("🔍 Missing Data")

    # Summary
    missing_summary = df.isnull().sum()
    st.write(missing_summary[missing_summary > 0])

    # Heatmap
    if missing_summary.sum() > 0:
        fig, ax = plt.subplots(figsize=(8, 4))
        sns.heatmap(df.isnull(), cbar=False, cmap="viridis", yticklabels=False, ax=ax)
        st.pyplot(fig)

    # Imputation
    method = st.selectbox("Choose imputation method", ["Mean", "Median", "Most Frequent", "Drop Rows"])
    if st.button("Apply Imputation"):
        df_copy = df.copy()
        if method == "Drop Rows":
            df_copy = df_copy.dropna()
        else:
            strategy = method.lower()
            imputer = SimpleImputer(strategy=strategy if strategy != "most frequent" else "most_frequent")
            df_copy[df_copy.columns] = imputer.fit_transform(df_copy)
        st.session_state.clean_df = df_copy
        st.success(f"Imputation applied using {method}")
        st.dataframe(df_copy.head())
        download_button(df_copy)

def show_imbalance():
    df = st.session_state.clean_df
    st.subheader("⚖️ Imbalanced Data (Classification Only)")

    target_col = st.selectbox("Select target column", df.columns)
    st.write(df[target_col].value_counts())

    fig, ax = plt.subplots()
    df[target_col].value_counts().plot(kind="bar", ax=ax)
    st.pyplot(fig)

    if st.button("Apply SMOTE (for balancing)"):
        # Ensure target is categorical or discrete
        if df[target_col].dtype in ["object", "category", "bool", "int"]:
            X = df.drop(columns=[target_col])
            y = df[target_col]
            smote = SMOTE()
            X_res, y_res = smote.fit_resample(X, y)
            balanced_df = pd.concat([pd.DataFrame(X_res, columns=X.columns),
                                     pd.Series(y_res, name=target_col)], axis=1)
            st.session_state.clean_df = balanced_df
            st.success("SMOTE applied! Class distribution balanced.")
            st.write(balanced_df[target_col].value_counts())
            download_button(balanced_df)
        else:
            st.warning("Target column must be categorical/discrete for SMOTE.")

def show_duplicates():
    df = st.session_state.clean_df
    st.subheader("🧹 Duplicates & Noise")
    dup_count = df.duplicated().sum()
    st.write(f"Found {dup_count} duplicate rows")

    if st.button("Remove Duplicates"):
        df_copy = df.drop_duplicates()
        st.session_state.clean_df = df_copy
        st.success(f"Removed {dup_count} duplicate rows")
        st.dataframe(df_copy.head())
        download_button(df_copy)

def show_dimensionality():
    df = st.session_state.clean_df
    st.subheader("📉 Dimensionality Reduction (PCA)")
    numeric_df = df.select_dtypes(include=["number"])

    if numeric_df.shape[1] < 2:
        st.warning("Not enough numeric features for PCA.")
        return

    pca = PCA(n_components=2)
    components = pca.fit_transform(numeric_df.fillna(0))
    st.write("Explained variance ratio:", pca.explained_variance_ratio_)

    fig, ax = plt.subplots()
    ax.scatter(components[:, 0], components[:, 1])
    st.pyplot(fig)

# -----------------------------
# Streamlit App Layout
# -----------------------------

st.set_page_config(page_title="Data Quality Toolkit", layout="wide")
st.title("🛠️ Data Quality Toolkit")

uploaded_file = st.file_uploader("Upload your CSV file", type=["csv"])
if uploaded_file is not None:
    # Initialize state if first upload
    if "clean_df" not in st.session_state or st.session_state.original_file != uploaded_file.name:
        df = load_data(uploaded_file)
        st.session_state.clean_df = df.copy()
        st.session_state.original_file = uploaded_file.name

    st.write("### Dataset Preview", st.session_state.clean_df.head())

    st.sidebar.title("Toolkit Modules")
    module = st.sidebar.radio(
        "Choose a module",
        ["Missing Data", "Imbalanced Data", "Duplicates/Noise", "Dimensionality Reduction"]
    )

    if module == "Missing Data":
        show_missing_data()
    elif module == "Imbalanced Data":
        show_imbalance()
    elif module == "Duplicates/Noise":
        show_duplicates()
    elif module == "Dimensionality Reduction":
        show_dimensionality()

    # Always show download of latest version
    st.markdown("---")
    st.write("### Download Current Dataset")
    download_button(st.session_state.clean_df)
else:
    st.info("Upload a CSV file to start")
