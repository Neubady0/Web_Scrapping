"""
Script de scraping que obtiene datos de libros desde https://books.toscrape.com.
Se extrae título, precio, disponibilidad, número de ejemplares y calificación
y se almacena todo en un archivo CSV usando pandas.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import List
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"


@dataclass
class Book:
    title: str
    price_gbp: float
    stock_available: int
    availability_text: str
    rating: int
    product_url: str
    upc: str
    category: str
    description: str


RATING_MAP = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}


def fetch_page(url: str) -> BeautifulSoup:
    """Descarga y parsea la página HTML, lanzando excepción si algo falla."""
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return BeautifulSoup(response.content, "html.parser")


@dataclass
class BookDetails:
    upc: str
    availability_text: str
    stock_available: int
    category: str
    description: str


def fetch_book_details(book_url: str) -> BookDetails:
    """Obtiene datos adicionales del detalle de cada libro."""
    detail_soup = fetch_page(book_url)

    info_rows = detail_soup.select("table.table.table-striped tr")
    info_map = {row.th.get_text(strip=True): row.td.get_text(strip=True) for row in info_rows}

    availability_text = info_map.get("Availability", "")
    stock_match = re.search(r"(\d+)", availability_text)
    stock_available = int(stock_match.group(1)) if stock_match else 0

    category_node = detail_soup.select_one("ul.breadcrumb li:nth-of-type(3) a")
    category = category_node.get_text(strip=True) if category_node else ""

    description_node = detail_soup.select_one("#product_description ~ p")
    description = description_node.get_text(strip=True) if description_node else ""

    return BookDetails(
        upc=info_map.get("UPC", ""),
        availability_text=availability_text,
        stock_available=stock_available,
        category=category,
        description=description,
    )


def parse_books(soup: BeautifulSoup) -> List[Book]:
    """
    Recorre los artículos de la página y convierte cada libro en una instancia Book.
    """
    books: List[Book] = []

    for article in soup.select("article.product_pod"):
        title = article.h3.a["title"]

        price_text = article.select_one("p.price_color").get_text(strip=True)
        price_gbp = float(price_text.replace("£", ""))

        rating_classes = article.select_one("p.star-rating")["class"]
        # La clase contiene "star-rating" y el nombre de la calificación
        rating_str = next((cls for cls in rating_classes if cls != "star-rating"), "Zero")
        rating = RATING_MAP.get(rating_str, 0)

        relative_url = article.h3.a["href"]
        product_url = urljoin(BASE_URL, relative_url)

        try:
            details = fetch_book_details(product_url)
        except Exception as exc:  # noqa: BLE001 - seguimos con valores por defecto
            details = BookDetails(
                upc="",
                availability_text=f"Detalle no disponible ({exc})",
                stock_available=0,
                category="",
                description="",
            )

        books.append(
            Book(
                title=title,
                price_gbp=price_gbp,
                stock_available=details.stock_available,
                availability_text=details.availability_text,
                rating=rating,
                product_url=product_url,
                upc=details.upc,
                category=details.category,
                description=details.description,
            )
        )

    return books


def save_books_to_csv(books: List[Book], csv_path: str) -> None:
    """
    Convierte la lista de libros en un DataFrame y la escribe en disco.
    """
    df = pd.DataFrame([asdict(book) for book in books])
    df.to_csv(csv_path, index=False)


def main() -> None:
    soup = fetch_page(BASE_URL)
    books = parse_books(soup)

    if not books:
        raise RuntimeError("No se pudieron extraer libros de la página.")

    save_books_to_csv(books, "books.csv")
    print(f"Se almacenaron {len(books)} libros en books.csv")


if __name__ == "__main__":
    main()
