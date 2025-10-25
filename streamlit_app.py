"""
Dashboard interactivo en Streamlit que analiza los datos extraídos de
https://books.toscrape.com y almacenados en books.csv.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_PATH = Path(__file__).with_name("books.csv")


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    """Carga el CSV y realiza pequeñas transformaciones para el dashboard."""
    df = pd.read_csv(path)
    df["price_gbp"] = df["price_gbp"].astype(float)
    df["rating"] = df["rating"].astype(int)
    df["category"] = df["category"].fillna("Sin categoría")
    df["description"] = df["description"].fillna("")
    df["availability_text"] = df["availability_text"].fillna("")
    return df


def apply_filters(
    df: pd.DataFrame,
    categories: list[str],
    price_range: tuple[float, float],
    rating_range: tuple[int, int],
    availability_only: bool,
    search_term: str,
) -> pd.DataFrame:
    """Aplica los filtros seleccionados por el usuario."""
    filtered = df[
        (df["price_gbp"].between(*price_range))
        & (df["rating"].between(*rating_range))
    ]

    if categories:
        filtered = filtered[filtered["category"].isin(categories)]

    if availability_only:
        filtered = filtered[filtered["stock_available"] > 0]

    if search_term:
        pattern = search_term.lower()
        filtered = filtered[
            filtered["title"].str.lower().str.contains(pattern)
            | filtered["description"].str.lower().str.contains(pattern)
        ]

    return filtered


def build_charts(df: pd.DataFrame) -> None:
    """Genera gráficos principales."""
    if df.empty:
        st.info("No hay datos que coincidan con los filtros actuales.")
        return

    price_by_category = (
        df.groupby("category", as_index=False)["price_gbp"]
        .mean()
        .sort_values("price_gbp", ascending=False)
    )

    rating_distribution = (
        df.groupby("rating", as_index=False)
        .size()
        .rename(columns={"size": "count"})
        .sort_values("rating")
    )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Precio medio por categoría")
        fig_price = px.bar(
            price_by_category,
            x="price_gbp",
            y="category",
            orientation="h",
            color_discrete_sequence=["#4C78A8"],
            labels={"price_gbp": "Precio medio (£)", "category": "Categoría"},
        )
        fig_price.update_layout(
            margin=dict(l=0, r=30, t=30, b=30),
            yaxis=dict(categoryorder="total ascending"),
        )
        st.plotly_chart(fig_price, use_container_width=True)

    with col2:
        st.subheader("Distribución de calificaciones")
        fig_rating = px.bar(
            rating_distribution,
            x="rating",
            y="count",
            color_discrete_sequence=["#F58518"],
            labels={"rating": "Calificación (estrellas)", "count": "Número de libros"},
        )
        fig_rating.update_layout(margin=dict(l=0, r=30, t=30, b=30))
        st.plotly_chart(fig_rating, use_container_width=True)


def main() -> None:
    st.set_page_config(
        page_title="Books to Scrape Dashboard",
        page_icon="📚",
        layout="wide",
    )

    st.title("📚 Catálogo Books to Scrape")
    st.caption(
        "Datos recopilados mediante scraping del sitio https://books.toscrape.com "
        "y almacenados en `books.csv`."
    )

    if not DATA_PATH.exists():
        st.error("No se encontró el archivo books.csv. Ejecuta primero web_scrapping.py.")
        st.stop()

    df = load_data(DATA_PATH)

    st.sidebar.header("Filtros")
    available_categories = sorted(df["category"].unique())
    selected_categories = st.sidebar.multiselect(
        "Categorías",
        options=available_categories,
        default=available_categories,
    )

    price_min, price_max = float(df["price_gbp"].min()), float(df["price_gbp"].max())
    selected_price_range = st.sidebar.slider(
        "Rango de precios (£)",
        min_value=price_min,
        max_value=price_max,
        value=(price_min, price_max),
        step=0.5,
    )

    rating_min, rating_max = int(df["rating"].min()), int(df["rating"].max())
    selected_rating_range = st.sidebar.slider(
        "Calificación (estrellas)",
        min_value=rating_min,
        max_value=rating_max,
        value=(rating_min, rating_max),
        step=1,
    )

    only_available = st.sidebar.checkbox("Solo libros con stock", value=False)
    search_term = st.sidebar.text_input("Buscar en título o descripción")

    filtered_df = apply_filters(
        df,
        categories=selected_categories,
        price_range=selected_price_range,
        rating_range=selected_rating_range,
        availability_only=only_available,
        search_term=search_term,
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Libros filtrados", len(filtered_df))
    col2.metric(
        "Precio medio (£)",
        f"{filtered_df['price_gbp'].mean():.2f}" if not filtered_df.empty else "—",
    )
    col3.metric(
        "Calificación media",
        f"{filtered_df['rating'].mean():.1f}" if not filtered_df.empty else "—",
    )

    st.subheader("Libros filtrados")
    st.dataframe(
        filtered_df[
            [
                "title",
                "category",
                "price_gbp",
                "rating",
                "stock_available",
                "availability_text",
                "product_url",
            ]
        ],
        use_container_width=True,
    )

    st.divider()
    build_charts(filtered_df)


if __name__ == "__main__":
    main()
