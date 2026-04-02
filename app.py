import requests
import streamlit as st

# =============================
# CONFIG
# =============================
API_BASE = "https://movie-rec-466x.onrender.com"  # FIXED
TMDB_IMG = "https://image.tmdb.org/t/p/w500"

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")

# =============================
# STYLES
# =============================
st.markdown(
    """
<style>
.block-container { padding-top: 1rem; padding-bottom: 2rem; max-width: 1400px; }
.small-muted { color:#6b7280; font-size: 0.92rem; }
.movie-title { font-size: 0.9rem; line-height: 1.15rem; height: 2.3rem; overflow: hidden; }
.card { border: 1px solid rgba(0,0,0,0.08); border-radius: 16px; padding: 14px; background: rgba(255,255,255,0.7); }
</style>
""",
    unsafe_allow_html=True,
)

# =============================
# STATE
# =============================
if "view" not in st.session_state:
    st.session_state.view = "home"
if "selected_tmdb_id" not in st.session_state:
    st.session_state.selected_tmdb_id = None

qp_view = st.query_params.get("view")
qp_id = st.query_params.get("id")

if qp_view in ("home", "details"):
    st.session_state.view = qp_view

if qp_id:
    try:
        st.session_state.selected_tmdb_id = int(qp_id)
        st.session_state.view = "details"
    except:
        pass


def goto_home():
    st.session_state.view = "home"
    st.query_params["view"] = "home"
    if "id" in st.query_params:
        del st.query_params["id"]
    st.rerun()


def goto_details(tmdb_id: int):
    st.session_state.view = "details"
    st.session_state.selected_tmdb_id = int(tmdb_id)
    st.query_params["view"] = "details"
    st.query_params["id"] = str(int(tmdb_id))
    st.rerun()


# =============================
# API
# =============================
@st.cache_data(ttl=30)
def api_get_json(path, params=None):
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=25)
        if r.status_code >= 400:
            return None, f"HTTP {r.status_code}"
        return r.json(), None
    except Exception as e:
        return None, str(e)


# =============================
# ✅ FIXED poster_grid FUNCTION
# =============================
def poster_grid(cards, cols=6, key_prefix="grid"):
    if not cards:
        st.info("No movies to show.")
        return

    for i in range(0, len(cards), cols):
        colset = st.columns(cols)
        row_cards = cards[i:i + cols]

        for c, card in enumerate(row_cards):
            with colset[c]:
                tmdb_id = card.get("tmdb_id")
                title = card.get("title", "Untitled")
                poster_url = card.get("poster_url")

                if poster_url:
                    st.image(poster_url, width=200)
                else:
                    st.write("🖼️ No poster")

                if st.button("Open", key=f"{key_prefix}_{i}_{c}_{tmdb_id}"):
                    if tmdb_id:
                        goto_details(tmdb_id)

                st.markdown(
                    f"<div class='movie-title'>{title}</div>",
                    unsafe_allow_html=True,
                )


# =============================
# SIDEBAR
# =============================
with st.sidebar:
    st.markdown("## 🎬 Menu")

    if st.button("🏠 Home"):
        goto_home()

    st.markdown("---")

    home_category = st.selectbox(
        "Category",
        ["trending", "popular", "top_rated", "now_playing", "upcoming"],
    )

    grid_cols = st.slider("Grid columns", 4, 8, 6)


# =============================
# HEADER
# =============================
st.title("🎬 Movie Recommender")
st.divider()


# =============================
# HOME
# =============================
if st.session_state.view == "home":

    typed = st.text_input("Search movie")

    if typed:
        data, err = api_get_json("/tmdb/search", params={"query": typed})

        if data:
            cards = [
                {
                    "tmdb_id": m.get("id"),
                    "title": m.get("title"),
                    "poster_url": f"{TMDB_IMG}{m.get('poster_path')}"
                    if m.get("poster_path")
                    else None,
                }
                for m in data.get("results", [])
            ]

            poster_grid(cards, cols=grid_cols, key_prefix="search")

    else:
        home_cards, err = api_get_json(
            "/home", params={"category": home_category}
        )

        if home_cards:
            poster_grid(home_cards, cols=grid_cols, key_prefix="home")


# =============================
# DETAILS
# =============================
elif st.session_state.view == "details":

    tmdb_id = st.session_state.selected_tmdb_id

    if not tmdb_id:
        st.warning("No movie selected")
        st.stop()

    data, err = api_get_json(f"/movie/id/{tmdb_id}")

    if not data:
        st.error("Failed to load movie")
        st.stop()

    col1, col2 = st.columns([1, 2])

    with col1:
        if data.get("poster_url"):
            st.image(data["poster_url"])

    with col2:
        st.title(data.get("title"))
        st.write(data.get("overview"))

    st.divider()
    st.subheader("Recommendations")

    bundle, _ = api_get_json("/movie/search", params={"query": data.get("title")})

    if bundle:
        poster_grid(bundle.get("genre_recommendations", []), cols=grid_cols)
