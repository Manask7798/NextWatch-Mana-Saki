import urllib.parse as up
from typing import Any
import streamlit as st
from tantivy import Query, Index, SchemaBuilder, Occur

import utils

# Streamlit App-Setup
st.set_page_config(page_title="NextWatch", layout="wide")

# TMDB Bild-URLs
TMDB_PATH = "https://image.tmdb.org/t/p/original"
TMDB_PATH_SMALL = "https://image.tmdb.org/t/p/w200"

# Tantivy Index-Pfad
INDEX_PATH = "serien_300"

# Mapping Genre
GENRE_MAPPING = {
    "Drama": "Drama",
    "Krimi": "Crime",
    "Komödie": "Comedy",
    "Thriller": "Thriller",
    "Action": "Action",
    "Fantasy": "Fantasy",
    "Romantik": "Romance",
    "Abenteuer": "Adventure",
    "Animation": "Animation",
    "Doku": "Documentary",
}

# Mapping Länder
COUNTRY_MAPPING = {
    "Deutschland": "Germany",
    "USA": "United States",
    "Vereinigtes Königreich": "United Kingdom",
    "Frankreich": "France",
    "Spanien": "Spain",
    "Italien": "Italy",
    "Kanada": "Canada",
    "Japan": "Japan",
    "Südkorea": "Korea",
}

# -------------------- Tantivy Schema & Index --------------------
schema_builder = SchemaBuilder()

# Textfelder
schema_builder.add_text_field("wikidata", stored=True)
schema_builder.add_text_field("url", stored=True)
schema_builder.add_text_field("title", stored=True, tokenizer_name="en_stem")
schema_builder.add_text_field("description", stored=True, tokenizer_name="en_stem")
schema_builder.add_text_field("image", stored=True)
schema_builder.add_text_field("locations", stored=True)
schema_builder.add_text_field("countries", stored=True)
schema_builder.add_text_field("genres", stored=True)
schema_builder.add_text_field("tmdb_overview", stored=True, tokenizer_name="en_stem")
schema_builder.add_text_field("tmdb_poster_path", stored=True)
schema_builder.add_text_field("trailer", stored=True)

# Integerfelder
schema_builder.add_integer_field("id", stored=True, indexed=True)
schema_builder.add_integer_field("follower", stored=True, fast=True)
schema_builder.add_integer_field("score", stored=True, fast=True)
schema_builder.add_integer_field("start", stored=True, fast=True)
schema_builder.add_integer_field("tmdb_genre_ids", stored=True, indexed=True)
schema_builder.add_integer_field("tmdb_vote_count", stored=True, fast=True)

# Floatfelder
schema_builder.add_float_field("tmdb_popularity", stored=True, fast=True)
schema_builder.add_float_field("tmdb_vote_average", stored=True, fast=True)

# Facets (optional)
schema_builder.add_facet_field("facet_locations")
schema_builder.add_facet_field("facet_countries")
schema_builder.add_facet_field("facet_genres")

# Index öffnen + Searcher erstellen
schema = schema_builder.build()
index = Index(schema, path=str(INDEX_PATH))
searcher = index.searcher()

# -------------------- CSS laden --------------------
try:
    with open("styles.html", "r", encoding="utf-8") as f:
        st.markdown(f.read(), unsafe_allow_html=True)
except FileNotFoundError:
    st.error("Die Datei styles.html wurde nicht gefunden.")

# -------------------- Rating Icons --------------------
full_star = '<i class="fa-solid fa-star"></i>'
half_star = '<i class="fa-solid fa-star-half-stroke"></i>'
empty_star = '<i class="fa-regular fa-star"></i>'


# Klickbarer Header 
def header() -> None:
    st.markdown(
        """
        <div style="display:flex; align-items:center; justify-content:space-between; margin: 6px 0 18px 0;">
          <a href="?" target="_self"
             style="text-decoration:none;
                    font-size:2.4rem;
                    font-weight:800;
                    letter-spacing:-1px;
                    color:#e50914;">
            NextWatch
          </a>
        </div>
        """,
        unsafe_allow_html=True,
    )


# TMDB Vote Average 
def render_stars_from_tmdb(vote_avg: float) -> str:
    if vote_avg is None:
        return ""
    rating_5 = vote_avg / 2.0
    full = int(rating_5)
    half = 1 if rating_5 - full >= 0.5 else 0
    empty = 5 - full - half
    return full_star * full + half_star * half + empty_star * empty


# Query-Parameter lesen
def get_qp() -> dict[str, Any]:
    return getattr(st, "query_params", {})


# -------------------- Routing Query Params --------------------
qp = get_qp()
view = qp.get("view")     
selected_id = qp.get("id")    
page_param = qp.get("page")   

# Page aus URL übernehmen
if page_param:
    try:
        st.session_state["page"] = int(page_param)
    except ValueError:
        pass

# Suchbegriff aus Session
q = st.session_state.get("search_query", "")

# -------------------- Detailseite --------------------
if view == "detail" and selected_id:
    header()

    # Dokument über ID suchen
    q_t = index.parse_query(selected_id, ["id"])
    detail_hits = searcher.search(q_t, 1).hits

    if detail_hits:
        _, detail_address = detail_hits[0]
        detail_doc = searcher.doc(detail_address)

        # Basisdaten
        title = detail_doc["title"][0]
        overview_src = detail_doc["tmdb_overview"] or detail_doc["description"]
        overview = overview_src[0] if overview_src else "Keine Beschreibung verfügbar."

        # Poster
        poster_path = detail_doc["tmdb_poster_path"]
        bg_image_url = (TMDB_PATH + poster_path[0]) if poster_path else ""

        # Trailer-Key
        trailer_list = detail_doc["trailer"]
        trailer_key = trailer_list[0] if trailer_list else ""

        # Rating
        vote_avg = float(detail_doc["tmdb_vote_average"][0]) if detail_doc["tmdb_vote_average"] else 0.0

        # Jahr
        start_year_list = detail_doc["start"]
        year = str(start_year_list[0]) if start_year_list else ""

        # Länder
        countries_list = detail_doc["countries"]
        countries = ", ".join(countries_list) if countries_list else ""

        # Sterne
        stars = render_stars_from_tmdb(vote_avg)

        # Genres als Tags
        genres_list = detail_doc["genres"]
        genres_html = ""
        if genres_list:
            for g in genres_list:
                genres_html += f'<span class="hero-tag">{g}</span>'

        # Trailer 
        if trailer_key:
            video_html = (
                f'<div class="video-wrapper">'
                f'<iframe src="https://www.youtube.com/embed/{trailer_key}" allowfullscreen></iframe>'
                f"</div>"
            )
        elif bg_image_url:
            video_html = (
                f'<div class="poster-fallback">'
                f'<img src="{bg_image_url}" alt="cover">'
                f"</div>"
            )
        else:
            video_html = ""

        # Wikipedia-Link
        wiki_btn = ""
        if detail_doc["url"]:
            wiki_btn = (
                f'<br><br><a href="{detail_doc["url"][0]}" target="_blank" '
                f'class="page-btn" style="display:inline-block; margin-top:10px;">Wikipedia</a>'
            )

        # Detail-Layout als HTML
        hero_html = (
            f'<div class="hero-container">'
            f'<div class="hero-content">'
            f'<div class="hero-text-col">'
            f'<h1 class="hero-title">{title}</h1>'
            f'<div class="hero-meta">'
            f'<span style="color:#e50914; font-weight:bold;">{vote_avg:.1f}</span>'
            f"<span>{stars}</span>"
            f"<span>|</span>"
            f"<span>{year}</span>"
            f"<span>|</span>"
            f"<span>{countries}</span>"
            f"</div>"
            f'<div class="hero-tags">{genres_html}</div>'
            f'<div class="hero-desc">{overview}{wiki_btn}</div>'
            f"</div>"
            f'<div class="hero-video-col">{video_html}</div>'
            f"</div>"
            f"</div>"
        )

        st.markdown(hero_html, unsafe_allow_html=True)
    st.stop()

# -------------------- Startseite --------------------
header()

# Filter-UI
with st.container():
    st.markdown("### Filter")

    col_inputs, col_sliders = st.columns([1, 1])

    # Dropdowns (Multiselect)
    with col_inputs:
        st.multiselect("Genre", options=sorted(list(GENRE_MAPPING.keys())), key="filter_genres")
        st.multiselect("Länder", options=sorted(list(COUNTRY_MAPPING.keys())), key="filter_countries")

    # Slider-Filter
    with col_sliders:
        help_quality = (
            "Qualität (Durchschnittsnote):\n"
            "Das ist der Durchschnittswert aller Bewertungen, die Nutzer auf TMDB abgegeben haben "
            "(Original-Skala 0 bis 10). Dein Code rechnet das für die Anzeige in 0 bis 5 Sterne um."
        )
        help_votes = (
            "Popularität (Anzahl Stimmen):\n"
            "Dieser Wert zeigt, wie bekannt oder populär eine Serie ist. Eine hohe Anzahl an Stimmen "
            "bedeutet, dass sehr viele Menschen die Serie gesehen haben."
        )

        st.slider("Qualität", min_value=0, max_value=5, value=0, step=1, key="filter_min_stars", help=help_quality)
        st.slider(
            "Popularität",
            min_value=0,
            max_value=5000,
            value=0,
            step=100,
            key="filter_min_vote_count",
            help=help_votes,
        )

    # Aktive Filter anzeigen
    filters_info = []

    selected_stars = st.session_state.get("filter_min_stars", 0)
    if selected_stars > 0:
        filters_info.append(f"Bewertung ≥ {selected_stars}★")

    selected_votes = st.session_state.get("filter_min_vote_count", 0)
    if selected_votes > 0:
        filters_info.append(f"Stimmen ≥ {selected_votes}")

    if filters_info:
        st.caption("Aktive Filter: " + " | ".join(filters_info))
    else:
        st.caption("Alle Ergebnisse anzeigen.")

# Suchfeld
query_text = st.text_input("Suchbegriff eingeben", value="", placeholder="z. B. Breaking Bad, Dark, etc. ...")

# Suche starten 
if st.button("Suchen", type="primary"):
    if not query_text:
        st.info("Bitte gib einen Suchbegriff ein.")
    else:
        st.session_state["search_query"] = query_text
        st.session_state["page"] = 1
        st.rerun()

# -------------------- Suche & Pagination --------------------
SEARCH_LIMIT = 400
PAGE_SIZE = 14

# Query vorbereiten
query = (q or "").lower().strip()
terms = query.split()

# Tantivy Query
if terms:
    boolean_parts = []
    for term in terms:
        u_q = index.parse_query(term, ["title"])
        boolean_parts.append((Occur.Must, u_q))
    boolean_query = Query.boolean_query(boolean_parts)
else:
    boolean_query = index.parse_query("*", ["title"])

# Suche im Index
hits = searcher.search(boolean_query, SEARCH_LIMIT).hits

if not hits:
    st.warning("Keine Ergebnisse gefunden.")
else:
    # Filterwerte aus Session
    selected_genres_de = st.session_state.get("filter_genres", [])
    selected_countries_de = st.session_state.get("filter_countries", [])

    user_stars = st.session_state.get("filter_min_stars", 0)
    min_rating_val = user_stars * 2.0
    min_vote_count = st.session_state.get("filter_min_vote_count", 0)

    # Treffer filtern
    filtered_results = []
    for score, addr in hits:
        doc = searcher.doc(addr)

        genres = doc["genres"]
        countries = doc["countries"]
        locations = doc["locations"]

        vote_avg = float(doc["tmdb_vote_average"][0]) if doc["tmdb_vote_average"] else 0.0
        vote_count = int(doc["tmdb_vote_count"][0]) if doc["tmdb_vote_count"] else 0

        # Genre-Filter
        if selected_genres_de:
            genre_text = " ".join(genres).lower() if genres else ""
            search_terms_genre = [(GENRE_MAPPING.get(g_de, g_de)).lower() for g_de in selected_genres_de]
            if not any(term in genre_text for term in search_terms_genre):
                continue

        # Länder/Location-Filter
        if selected_countries_de:
            c_text = " ".join(countries).lower() if countries else ""
            l_text = " ".join(locations).lower() if locations else ""
            full_geo_text = c_text + " " + l_text
            search_terms_country = [(COUNTRY_MAPPING.get(c_de, c_de)).lower() for c_de in selected_countries_de]
            if not any(term in full_geo_text for term in search_terms_country):
                continue

        # Mindestbewertung
        if vote_avg < min_rating_val:
            continue

        # Mindeststimmen
        if vote_count < min_vote_count:
            continue

        filtered_results.append((score, doc))

    # Ergebnisanzahl + Seiten
    total_results = len(filtered_results)
    if total_results == 0:
        st.warning("Keine Ergebnisse für diese Filterkombination.")
    else:
        total_pages = (total_results + PAGE_SIZE - 1) // PAGE_SIZE

        # Aktuelle Seite begrenzen
        current_page = st.session_state.get("page", 1)
        current_page = max(1, min(current_page, total_pages))
        st.session_state["page"] = current_page

        #Ergebnisse für die Seite
        start = (current_page - 1) * PAGE_SIZE
        end = start + PAGE_SIZE
        page_results = filtered_results[start:end]

        st.subheader(f"Ergebnisse (Seite {current_page} von {total_pages})")

        # -------------------- Cards --------------------
        cards_html = ['<div class="grid">']
        for score, doc in page_results:
            vote_avg = float(doc["tmdb_vote_average"][0]) if doc["tmdb_vote_average"] else 0.0
            stars_html = render_stars_from_tmdb(vote_avg)

            rating_html = ""
            if vote_avg:
                rating_html = (
                    f'<div class="rating-text">TMDB: {vote_avg:.1f}</div>'
                    f'<div class="rating-stars">{stars_html}</div>'
                )

            doc_id = doc["id"][0]
            title = doc["title"][0]
            poster = doc["tmdb_poster_path"]
            poster_url = (TMDB_PATH_SMALL + poster[0]) if poster else ""
            href = f"?view=detail&id={doc_id}"
            img_tag = f'<img src="{poster_url}" loading="lazy" alt="poster">' if poster_url else ""

            cards_html.append(
                f'<a class="card" href="{href}" target="_self">'
                f"{img_tag}<div class=\"t\">{title}</div>{rating_html}</a>"
            )

        cards_html.append("</div>")
        st.markdown("".join(cards_html), unsafe_allow_html=True)

        st.write("")

        # -------------------- Pagination Buttons --------------------
        MAX_PAGE_BUTTONS = 10
        start_page = max(1, current_page - MAX_PAGE_BUTTONS // 2)
        end_page = start_page + MAX_PAGE_BUTTONS - 1

        if end_page > total_pages:
            end_page = total_pages
            start_page = max(1, end_page - MAX_PAGE_BUTTONS + 1)

        page_numbers = list(range(start_page, end_page + 1))

        pagination_html = '<div class="pagination">'

        # Prev
        if current_page > 1:
            pagination_html += f'<a href="?page={current_page-1}" class="page-btn" target="_self">«</a>'
        else:
            pagination_html += '<span class="page-btn disabled">«</span>'

        # Page numbers
        for p in page_numbers:
            active = "active" if p == current_page else ""
            pagination_html += f'<a href="?page={p}" class="page-btn {active}" target="_self">{p}</a>'

        # Next
        if current_page < total_pages:
            pagination_html += f'<a href="?page={current_page+1}" class="page-btn" target="_self">»</a>'
        else:
            pagination_html += '<span class="page-btn disabled">»</span>'

        pagination_html += "</div>"
        st.markdown(pagination_html, unsafe_allow_html=True)
