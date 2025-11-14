import streamlit as st
import mysql.connector
from mysql.connector import Error
import hashlib

# -------------------------------------------------------
# PAGE SETTINGS
# -------------------------------------------------------
st.set_page_config(page_title="Smart Recipe Recommender", page_icon="🍳", layout="wide")

# -------------------------------------------------------
# DATABASE CONFIG
# -------------------------------------------------------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "2005",
    "database": "recipe_recommender"
}

# -------------------------------------------------------
# CONNECT TO DATABASE
# -------------------------------------------------------
def create_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        st.error(f"Database Error: {e}")
        return None

conn = create_connection()
if not conn:
    st.stop()

# -------------------------------------------------------
# AUTH HELPERS
# -------------------------------------------------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_user(conn, username, password):
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash FROM users WHERE username=%s", (username,))
    row = cursor.fetchone()
    return row and row[0] == hash_password(password)

def register_user(conn, username, password):
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                       (username, hash_password(password)))
        conn.commit()
        return True
    except:
        return False

# -------------------------------------------------------
# LOGIN STATE
# -------------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = None

# -------------------------------------------------------
# LOGIN / REGISTER UI
# -------------------------------------------------------
if not st.session_state.logged_in:
    st.title("🔐 Login to Continue")

    login_tab, register_tab = st.tabs(["Login", "Register"])

    # ---------------------- LOGIN ----------------------
    with login_tab:
        username = st.text_input("Username", key="login_user")
        password = st.text_input("Password", type="password", key="login_pass")

        if st.button("Login", key="login_btn"):
            if verify_user(conn, username, password):
                st.session_state.logged_in = True
                st.session_state.username = username
                st.success("Login successful 🎉")
                st.rerun()
            else:
                st.error("Invalid username or password")

    # ---------------------- REGISTER ----------------------
    with register_tab:
        new_u = st.text_input("New Username", key="reg_user")
        new_p = st.text_input("New Password", type="password", key="reg_pass")

        if st.button("Register", key="reg_btn"):
            if register_user(conn, new_u, new_p):
                st.success("User registered! Please login now.")
            else:
                st.error("Username already exists!")

    st.stop()

# -------------------------------------------------------
# SIDEBAR LOGOUT
# -------------------------------------------------------
st.sidebar.title("Account")
st.sidebar.write(f"Logged in as **{st.session_state.username}**")

if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.session_state.username = None
    st.rerun()

# -------------------------------------------------------
# APP TITLE
# -------------------------------------------------------
st.title("🍳 Smart Recipe Recommender System")

# -------------------------------------------------------
# RECIPE RECOMMENDER
# -------------------------------------------------------
def recommend_recipes(conn, type_, diff, max_time, ingredients):
    if not ingredients:
        return []
    cursor = conn.cursor(dictionary=True)
    placeholder = ", ".join(["%s"] * len(ingredients))

    query = f"""
        SELECT DISTINCT r.recipe_id, r.name, r.type, r.difficulty,
               r.time_required, r.steps
        FROM recipes r
        JOIN recipe_ingredients ri USING (recipe_id)
        JOIN ingredients i USING (ingredient_id)
        WHERE r.type=%s AND r.difficulty=%s
          AND r.time_required <= %s
          AND i.name IN ({placeholder})
    """

    cursor.execute(query, [type_, diff, max_time] + ingredients)
    return cursor.fetchall()

# -------------------------------------------------------
# TABS
# -------------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🍽 Recommend Recipes",
    "➕ Add Recipe",
    "💬 Reviews",
    "✏️ Update/Delete",
    "🔎 Advanced Queries"
])

# -------------------------------------------------------
# TAB 1 — RECOMMEND RECIPES
# -------------------------------------------------------
with tab1:
    st.header("🍴 Get Recipe Recommendations")

    type_ = st.selectbox("Type", ["Veg", "Non-Veg"], key="rec_type")
    diff = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], key="rec_diff")
    max_time = st.slider("Maximum Time (mins)", 10, 120, 30, key="rec_time")

    cur = conn.cursor()
    cur.execute("SELECT name FROM ingredients")
    all_ing = [i[0] for i in cur.fetchall()]

    selected_ing = st.multiselect("Ingredients you have:", all_ing, key="rec_ing")

    if st.button("Search Recipes", key="btn_search"):
        st.session_state.results = recommend_recipes(conn, type_, diff, max_time, selected_ing)

    if "results" in st.session_state:
        res = st.session_state.results
        if res:
            names = [r["name"] for r in res]

            chosen = st.selectbox("Select Recipe", names, key="rec_select")
            r = next(x for x in res if x["name"] == chosen)

            st.subheader(r["name"])
            st.write(f"Type: {r['type']}")
            st.write(f"Difficulty: {r['difficulty']}")
            st.write(f"Time Required: {r['time_required']} minutes")
            st.write("Steps:")
            st.write(r["steps"])

            st.subheader("⭐ Add Review")
            rate = st.slider("Rating", 1, 5, key="rec_rate")
            comm = st.text_area("Comment", key="rec_comment")

            if st.button("Submit Review", key="rec_submit"):
                c = conn.cursor()
                c.callproc("add_review", [st.session_state.username, r["recipe_id"], rate, comm])
                conn.commit()
                st.success("Review added!")

# -------------------------------------------------------
# TAB 2 — ADD RECIPE
# -------------------------------------------------------
with tab2:
    st.header("➕ Add New Recipe")

    name = st.text_input("Recipe Name", key="add_name")
    t = st.selectbox("Type", ["Veg", "Non-Veg"], key="add_type")
    d = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], key="add_diff")
    time_req = st.number_input("Time Required (mins)", 1, key="add_time")
    steps = st.text_area("Steps", key="add_steps")
    ingredients_text = st.text_area("Ingredients (comma-separated)", key="add_inglist")

    if st.button("Add Recipe", key="add_btn"):
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO recipes(name, type, difficulty, time_required, steps)
            VALUES (%s, %s, %s, %s, %s)
        """, (name, t, d, time_req, steps))

        rid = cur.lastrowid

        for ing in [i.strip() for i in ingredients_text.split(",") if i.strip()]:
            cur.execute("INSERT IGNORE INTO ingredients (name) VALUES (%s)", (ing,))
            cur.execute("SELECT ingredient_id FROM ingredients WHERE name=%s", (ing,))
            iid = cur.fetchone()[0]
            cur.execute("INSERT INTO recipe_ingredients(recipe_id, ingredient_id) VALUES (%s,%s)", (rid, iid))

        conn.commit()
        st.success("Recipe added successfully!")

# -------------------------------------------------------
# TAB 3 — REVIEWS + TRIGGER LOGS
# -------------------------------------------------------
with tab3:
    st.header("💬 All Reviews")

    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT rv.review_id, u.username, r.name AS recipe, rv.rating, rv.comment
        FROM reviews rv
        JOIN users u USING(user_id)
        JOIN recipes r USING(recipe_id)
        ORDER BY rv.review_id DESC
    """)
    st.write(cur.fetchall())

    st.header("📜 Trigger Logs")
    cur.execute("SELECT * FROM review_log ORDER BY created_at DESC")
    st.write(cur.fetchall())

# -------------------------------------------------------
# TAB 4 — UPDATE / DELETE
# -------------------------------------------------------
with tab4:
    st.header("✏️ Update or Delete Recipes")

    cur = conn.cursor()
    cur.execute("SELECT recipe_id, name FROM recipes")
    rows = cur.fetchall()

    if rows:
        rmap = {name: rid for rid, name in rows}
        sel = st.selectbox("Select Recipe", list(rmap.keys()), key="upd_select")
        rid = rmap[sel]

        newname = st.text_input("New Name", sel, key="upd_name")
        newsteps = st.text_area("New Steps", key="upd_steps")
        newdiff = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], key="upd_diff")
        newtype = st.selectbox("Type", ["Veg", "Non-Veg"], key="upd_type")

        if st.button("Update Recipe", key="upd_btn"):
            cur.execute("""
                UPDATE recipes
                SET name=%s, steps=%s, difficulty=%s, type=%s
                WHERE recipe_id=%s
            """, (newname, newsteps, newdiff, newtype, rid))
            conn.commit()
            st.success("Updated!")

        if st.button("Delete Recipe", key="del_btn"):
            cur.execute("DELETE FROM recipes WHERE recipe_id=%s", (rid,))
            conn.commit()
            st.success("Deleted successfully!")
    else:
        st.info("No recipes in database.")

# -------------------------------------------------------
# TAB 5 — ADVANCED QUERIES
# -------------------------------------------------------
with tab5:
    st.header("🔎 Advanced SQL Queries")

    if st.button("Recipes with more ingredients than average", key="q1"):
        cur = conn.cursor()
        cur.execute("""
            SELECT name FROM recipes
            WHERE recipe_id IN (
                SELECT recipe_id
                FROM recipe_ingredients
                GROUP BY recipe_id
                HAVING COUNT(*) >
                    (SELECT AVG(c) FROM (SELECT COUNT(*) c FROM recipe_ingredients GROUP BY recipe_id) x)
            )
        """)
        st.write(cur.fetchall())

    if st.button("Show recipes with ingredients", key="q2"):
        cur = conn.cursor()
        cur.execute("""
            SELECT r.name, GROUP_CONCAT(i.name)
            FROM recipes r
            JOIN recipe_ingredients ri USING(recipe_id)
            JOIN ingredients i USING(ingredient_id)
            GROUP BY r.recipe_id
        """)
        st.write(cur.fetchall())

    if st.button("Show average rating per recipe", key="q3"):
        cur = conn.cursor()
        cur.execute("""
            SELECT r.name, AVG(rv.rating)
            FROM recipes r
            LEFT JOIN reviews rv USING(recipe_id)
            GROUP BY r.recipe_id
        """)
        st.write(cur.fetchall())
