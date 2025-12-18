# ================= IMPORTS =================
import streamlit as st
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px

# ================= PAGE CONFIG =================
st.set_page_config(
    page_title="Nutrition Paradox Dashboard",
    layout="wide",
    page_icon="⚖️"
)

# ================= LIGHT THEME =================
st.markdown(
    """
    <style>
    body { background-color: #f5f7fb; color: #1f2937; }
    h1, h2, h3 { color: #111827; }

    [data-testid="stMetric"] {
        background-color: white;
        padding: 18px;
        border-radius: 12px;
        border-left: 6px solid #4f8df5;
        box-shadow: 0 4px 10px rgba(0,0,0,0.08);
    }

    section[data-testid="stSidebar"] {
        background-color: #eef2ff;
    }

    .block-container {
        padding-top: 2rem;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# ================= DB CONNECTION =================
@st.cache_resource
def get_connection():
    return sqlite3.connect("nutrition_paradox.db", check_same_thread=False)

conn = get_connection()

# ================= TITLE =================
st.markdown(
    "<h1 style='text-align:center;'>⚖️ Nutrition Paradox Dashboard</h1>",
    unsafe_allow_html=True
)
st.markdown(
    "<p style='text-align:center;'>Global Obesity & Malnutrition Analysis (2012–2022)</p>",
    unsafe_allow_html=True
)

st.divider()

# ================= SIDEBAR FILTERS =================
st.sidebar.header("🔎 Filters")

years = pd.read_sql(
    "SELECT DISTINCT Year FROM obesity ORDER BY Year", conn
)["Year"].tolist()

countries = pd.read_sql(
    "SELECT DISTINCT Country FROM obesity WHERE Country IS NOT NULL", conn
)["Country"].tolist()

selected_year = st.sidebar.selectbox("Select Year", years, index=len(years) - 1)
selected_country = st.sidebar.selectbox("Select Country", countries)

# ================= KPI SECTION =================
k1 = pd.read_sql("SELECT COUNT(*) c FROM obesity", conn)["c"][0]
k2 = pd.read_sql("SELECT COUNT(*) c FROM malnutrition", conn)["c"][0]
k3 = pd.read_sql(
    "SELECT COUNT(DISTINCT Country) c FROM obesity", conn
)["c"][0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("🍔 Obesity Records", k1)
c2.metric("🍎 Malnutrition Records", k2)
c3.metric("🌍 Countries", k3)
c4.metric("📅 Year", selected_year)

st.divider()

# ======================================================
# 1️⃣ LINE – GLOBAL TRENDS
# ======================================================
st.subheader("1️⃣ Global Obesity & Malnutrition Trends")

df_trend = pd.read_sql(
    """
    SELECT o.Year,
           AVG(o.Mean_Estimate) AS Obesity,
           AVG(m.Mean_Estimate) AS Malnutrition
    FROM obesity o
    JOIN malnutrition m ON o.Year = m.Year
    GROUP BY o.Year
    ORDER BY o.Year
    """,
    conn,
)

st.line_chart(df_trend.set_index("Year"))

# ======================================================
# 2️⃣ BAR – TOP 10 COUNTRIES
# ======================================================
st.subheader("2️⃣ Top 10 Countries by Obesity vs Malnutrition")

df_top = pd.read_sql(
    """
    SELECT o.Country,
           AVG(o.Mean_Estimate) AS Obesity,
           AVG(m.Mean_Estimate) AS Malnutrition
    FROM obesity o
    JOIN malnutrition m ON o.Country = m.Country
    GROUP BY o.Country
    ORDER BY Obesity DESC
    LIMIT 10
    """,
    conn,
)

st.bar_chart(df_top.set_index("Country"))

# ======================================================
# 3️⃣ MAP – OBESITY
# ======================================================
st.subheader("3️⃣ World Map – Obesity Levels")

df_map = pd.read_sql(
    """
    SELECT Country, AVG(Mean_Estimate) AS Value
    FROM obesity
    WHERE Year = ?
    GROUP BY Country
    """,
    conn,
    params=(selected_year,),
)

fig = px.choropleth(
    df_map,
    locations="Country",
    locationmode="country names",
    color="Value",
    color_continuous_scale="Blues",
)
st.plotly_chart(fig, use_container_width=True)

# ======================================================
# 4️⃣ STACKED BAR – GENDER
# ======================================================
st.subheader("4️⃣ Obesity & Malnutrition by Gender")

df_gender = pd.read_sql(
    """
    SELECT Gender, AVG(Mean_Estimate) AS Value, 'Obesity' AS Type
    FROM obesity
    GROUP BY Gender
    UNION ALL
    SELECT Gender, AVG(Mean_Estimate), 'Malnutrition'
    FROM malnutrition
    GROUP BY Gender
    """,
    conn,
)

fig = px.bar(
    df_gender, x="Gender", y="Value", color="Type", barmode="stack"
)
st.plotly_chart(fig, use_container_width=True)

# ======================================================
# 5️⃣ PIE – OBESITY LEVEL
# ======================================================
st.subheader("5️⃣ Country Count by Obesity Level")

df_pie = pd.read_sql(
    """
    SELECT
      CASE
        WHEN Mean_Estimate < 10 THEN 'Low'
        WHEN Mean_Estimate BETWEEN 10 AND 20 THEN 'Medium'
        ELSE 'High'
      END AS Level,
      COUNT(DISTINCT Country) AS Count
    FROM obesity
    GROUP BY Level
    """,
    conn,
)

fig = px.pie(df_pie, names="Level", values="Count")
st.plotly_chart(fig, use_container_width=True)

# ======================================================
# 6️⃣ HEATMAP – CI WIDTH
# ======================================================
st.subheader("6️⃣ CI_Width Distribution by Region")

df_heat = pd.read_sql(
    """
    SELECT Region, AVG(CI_Width) AS CI
    FROM malnutrition
    WHERE Region IS NOT NULL
    GROUP BY Region
    """,
    conn,
)

fig, ax = plt.subplots()
sns.heatmap(df_heat.set_index("Region"), annot=True, cmap="Reds", ax=ax)
st.pyplot(fig)

# ======================================================
# 7️⃣ DUAL LINE – COUNTRY TREND
# ======================================================
st.subheader("7️⃣ Country Trend: Obesity vs Malnutrition")

df_country = pd.read_sql(
    """
    SELECT o.Year,
           AVG(o.Mean_Estimate) AS Obesity,
           AVG(m.Mean_Estimate) AS Malnutrition
    FROM obesity o
    JOIN malnutrition m
      ON o.Year = m.Year AND o.Country = m.Country
    WHERE o.Country = ?
    GROUP BY o.Year
    ORDER BY o.Year
    """,
    conn,
    params=(selected_country,),
)

st.line_chart(df_country.set_index("Year"))

# ======================================================
# 8️⃣ SCATTER
# ======================================================
st.subheader("8️⃣ Obesity vs Malnutrition (Country-wise)")

df_scatter = pd.read_sql(
    """
    SELECT o.Country,
           AVG(o.Mean_Estimate) AS Obesity,
           AVG(m.Mean_Estimate) AS Malnutrition
    FROM obesity o
    JOIN malnutrition m ON o.Country = m.Country
    GROUP BY o.Country
    """,
    conn,
)

fig = px.scatter(
    df_scatter, x="Obesity", y="Malnutrition", hover_name="Country"
)
st.plotly_chart(fig, use_container_width=True)

# ======================================================
# 9️⃣ TREEMAP
# ======================================================
st.subheader("9️⃣ Malnutrition Burden by Region")

df_tree = pd.read_sql(
    """
    SELECT
      COALESCE(Region, 'Unknown') AS Region,
      Country,
      AVG(Mean_Estimate) AS Value
    FROM malnutrition
    WHERE Country IS NOT NULL
    GROUP BY Region, Country
    """,
    conn,
)

fig = px.treemap(df_tree, path=["Region", "Country"], values="Value")
st.plotly_chart(fig, use_container_width=True)

# ======================================================
# 🔟 SUNBURST – DECOMPOSITION ALTERNATIVE
# ======================================================
st.subheader("🔟 Hierarchical Drill-Down (Sunburst)")

df_sun = pd.read_sql(
    """
    SELECT
      COALESCE(Region, 'Unknown') AS Region,
      Country,
      Gender,
      AVG(Mean_Estimate) AS Value
    FROM malnutrition
    WHERE Country IS NOT NULL AND Gender IS NOT NULL
    GROUP BY Region, Country, Gender
    """,
    conn,
)

fig = px.sunburst(
    df_sun,
    path=["Region", "Country", "Gender"],
    values="Value",
)
st.plotly_chart(fig, use_container_width=True)

# ======================================================
# 🧠 SUMMARY
# ======================================================
st.divider()
st.subheader("🧠 Summary & Insights")

st.markdown(
    """
    - Obesity shows a rising global trend.
    - Malnutrition remains critical in several regions.
    - Some countries face a dual burden.
    - Gender-wise analysis highlights vulnerable groups.
    - Hierarchical visuals support policy-level decisions.
    """
)
