# app.py ─ Sales Intelligence Hub  (Streamlit Dashboard)
# Run:  streamlit run app.py
# Install deps: pip install streamlit mysql-connector-python pandas plotly

import streamlit as st
import pandas as pd
import plotly.express as px
from db import run_query, run_insert

# ──────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ──────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Sales Intelligence Hub",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ──────────────────────────────────────────────────────────────────────────────
# SESSION STATE INIT
# ──────────────────────────────────────────────────────────────────────────────
for key, default in {
    "logged_in": False,
    "username": "",
    "role": "",
    "branch_id": None,
    "branch_name": "All Branches"
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ──────────────────────────────────────────────────────────────────────────────
# HELPER: branch filter clause
# ──────────────────────────────────────────────────────────────────────────────
def branch_clause(alias="cs"):
    if st.session_state["role"] == "Admin":
        return f"AND {alias}.branch_id = {st.session_state['branch_id']}"
    return ""

# ──────────────────────────────────────────────────────────────────────────────
# LOGIN PAGE
# ──────────────────────────────────────────────────────────────────────────────
def login_page():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<h1 style='text-align:center'>📊 Sales Intelligence Hub</h1>", unsafe_allow_html=True)
        st.markdown("<h4 style='text-align:center;color:grey'>Branch-Based Sales Management System</h4>", unsafe_allow_html=True)
        st.markdown("---")
        username = st.text_input("👤 Username")
        password = st.text_input("🔒 Password", type="password")
        if st.button("Login", use_container_width=True, type="primary"):
            rows = run_query(
                "SELECT * FROM users WHERE username=%s AND password=%s",
                (username, password)
            )
            if rows:
                u = rows[0]
                st.session_state["logged_in"]   = True
                st.session_state["username"]    = u["username"]
                st.session_state["role"]        = u["role"]
                st.session_state["branch_id"]   = u["branch_id"]
                if u["branch_id"]:
                    br = run_query("SELECT branch_name FROM branches WHERE branch_id=%s", (u["branch_id"],))
                    st.session_state["branch_name"] = br[0]["branch_name"] if br else "Unknown"
                else:
                    st.session_state["branch_name"] = "All Branches"
                st.rerun()
            else:
                st.error("❌ Invalid username or password")

# ──────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ──────────────────────────────────────────────────────────────────────────────
def sidebar():
    with st.sidebar:
        st.markdown(f"### 👤 {st.session_state['username']}")
        st.markdown(f"**Role:** {st.session_state['role']}")
        st.markdown(f"**Branch:** {st.session_state['branch_name']}")
        st.markdown("---")
        page = st.radio("📂 Navigation", [
            "🏠 Dashboard",
            "➕ Add Sale",
            "💳 Add Payment",
            "📋 Sales Report",
            "💰 Pending Payments",
            "📊 Analytics",
            "🔍 SQL Queries"
        ])
        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True):
            for k in ["logged_in","username","role","branch_id","branch_name"]:
                st.session_state[k] = False if k=="logged_in" else (None if k=="branch_id" else "")
            st.rerun()
    return page

# ──────────────────────────────────────────────────────────────────────────────
# PAGE: DASHBOARD (KPIs)
# ──────────────────────────────────────────────────────────────────────────────
def page_dashboard():
    st.title("🏠 Dashboard Overview")
    bc = branch_clause()

    kpis = run_query(f"""
        SELECT
            COUNT(*) AS total_sales,
            COALESCE(SUM(gross_sales), 0)     AS total_gross,
            COALESCE(SUM(received_amount), 0) AS total_received,
            COALESCE(SUM(pending_amount), 0)  AS total_pending,
            SUM(status='Open')  AS open_sales,
            SUM(status='Close') AS closed_sales
        FROM customer_sales cs WHERE 1=1 {bc}
    """)
    k = kpis[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💼 Total Sales",        k["total_sales"])
    c2.metric("💰 Gross Sales",        f"₹{k['total_gross']:,.0f}")
    c3.metric("✅ Received Amount",    f"₹{k['total_received']:,.0f}")
    c4.metric("⏳ Pending Amount",     f"₹{k['total_pending']:,.0f}")

    c5, c6 = st.columns(2)
    c5.metric("🟢 Open Sales",   k["open_sales"])
    c6.metric("🔴 Closed Sales", k["closed_sales"])

    st.markdown("---")

    # Branch-wise chart (Super Admin only)
    if st.session_state["role"] == "Super Admin":
        bw = run_query("""
            SELECT b.branch_name,
                   SUM(cs.gross_sales) AS gross,
                   SUM(cs.received_amount) AS received,
                   SUM(cs.pending_amount) AS pending
            FROM customer_sales cs
            JOIN branches b ON cs.branch_id = b.branch_id
            GROUP BY b.branch_name
        """)
        if bw:
            df = pd.DataFrame(bw)
            fig = px.bar(df, x="branch_name",
                         y=["gross","received","pending"],
                         barmode="group",
                         title="Branch-wise Financial Summary",
                         labels={"value":"Amount (₹)", "branch_name":"Branch"},
                         color_discrete_map={"gross":"#636EFA","received":"#00CC96","pending":"#EF553B"})
            st.plotly_chart(fig, use_container_width=True)

    # Payment method pie
    pm = run_query(f"""
        SELECT ps.payment_method, SUM(ps.amount_paid) AS total
        FROM payment_splits ps
        JOIN customer_sales cs ON ps.sale_id = cs.sale_id
        WHERE 1=1 {bc}
        GROUP BY ps.payment_method
    """)
    if pm:
        df_pm = pd.DataFrame(pm)
        fig2 = px.pie(df_pm, names="payment_method", values="total",
                      title="Payment Method Distribution")
        col_pie, _ = st.columns([1, 1])
        col_pie.plotly_chart(fig2, use_container_width=True)

# ──────────────────────────────────────────────────────────────────────────────
# PAGE: ADD SALE
# ──────────────────────────────────────────────────────────────────────────────
def page_add_sale():
    st.title("➕ Add New Sale")
    with st.form("add_sale_form"):
        if st.session_state["role"] == "Super Admin":
            branches = run_query("SELECT branch_id, branch_name FROM branches")
            branch_map = {b["branch_name"]: b["branch_id"] for b in branches}
            sel_branch = st.selectbox("Branch", list(branch_map.keys()))
            branch_id = branch_map[sel_branch]
        else:
            branch_id = st.session_state["branch_id"]
            st.info(f"Branch: {st.session_state['branch_name']}")

        col1, col2 = st.columns(2)
        date         = col1.date_input("Sale Date")
        name         = col2.text_input("Customer Name")
        mobile       = col1.text_input("Mobile Number")
        product      = col2.selectbox("Product", ["DS", "DA", "BA", "FSD"])
        gross_sales  = st.number_input("Gross Sales Amount (₹)", min_value=0.0, step=1000.0)

        if st.form_submit_button("Save Sale", type="primary"):
            if not name or not mobile or gross_sales <= 0:
                st.error("Please fill all fields correctly.")
            else:
                try:
                    run_insert(
                        """INSERT INTO customer_sales
                           (branch_id, date, name, mobile_number, product_name, gross_sales)
                           VALUES (%s, %s, %s, %s, %s, %s)""",
                        (branch_id, date, name, mobile, product, gross_sales)
                    )
                    st.success(f"✅ Sale added for {name} — ₹{gross_sales:,.0f}")
                except Exception as e:
                    st.error(f"Error: {e}")

# ──────────────────────────────────────────────────────────────────────────────
# PAGE: ADD PAYMENT
# ──────────────────────────────────────────────────────────────────────────────
def page_add_payment():
    st.title("💳 Add Payment Split")
    bc = branch_clause()
    sales = run_query(f"""
        SELECT cs.sale_id, cs.name, cs.gross_sales,
               cs.received_amount, cs.pending_amount
        FROM customer_sales cs
        WHERE cs.status='Open' {bc}
        ORDER BY cs.sale_id DESC
    """)
    if not sales:
        st.info("No open sales found.")
        return

    sale_options = {f"#{s['sale_id']} — {s['name']} (Pending: ₹{s['pending_amount']:,.0f})": s["sale_id"]
                    for s in sales}
    with st.form("add_payment_form"):
        sel = st.selectbox("Select Sale", list(sale_options.keys()))
        sale_id = sale_options[sel]
        col1, col2 = st.columns(2)
        pay_date   = col1.date_input("Payment Date")
        amount     = col2.number_input("Amount Paid (₹)", min_value=1.0, step=500.0)
        method     = st.selectbox("Payment Method", ["Cash", "UPI", "Card"])

        if st.form_submit_button("Record Payment", type="primary"):
            chosen_sale = next(s for s in sales if s["sale_id"] == sale_id)
            if amount > chosen_sale["pending_amount"]:
                st.error(f"Amount exceeds pending balance of ₹{chosen_sale['pending_amount']:,.0f}")
            else:
                run_insert(
                    "INSERT INTO payment_splits (sale_id, payment_date, amount_paid, payment_method) VALUES (%s,%s,%s,%s)",
                    (sale_id, pay_date, amount, method)
                )
                st.success(f"✅ Payment of ₹{amount:,.0f} recorded via {method}!")
                st.rerun()

# ──────────────────────────────────────────────────────────────────────────────
# PAGE: SALES REPORT
# ──────────────────────────────────────────────────────────────────────────────
def page_sales_report():
    st.title("📋 Sales Report")
    bc = branch_clause()

    # Filters
    col1, col2, col3 = st.columns(3)
    status_filter = col1.selectbox("Status", ["All", "Open", "Close"])
    product_filter = col2.selectbox("Product", ["All", "DS", "DA", "BA", "FSD"])

    if st.session_state["role"] == "Super Admin":
        branches = run_query("SELECT branch_name FROM branches")
        b_options = ["All"] + [b["branch_name"] for b in branches]
        branch_filter = col3.selectbox("Branch", b_options)
    else:
        branch_filter = None

    where = "WHERE 1=1 " + bc
    if status_filter  != "All": where += f" AND cs.status='{status_filter}'"
    if product_filter != "All": where += f" AND cs.product_name='{product_filter}'"
    if branch_filter and branch_filter != "All":
        where += f" AND b.branch_name='{branch_filter}'"

    rows = run_query(f"""
        SELECT cs.sale_id, b.branch_name, cs.date, cs.name,
               cs.mobile_number, cs.product_name,
               cs.gross_sales, cs.received_amount,
               cs.pending_amount, cs.status
        FROM customer_sales cs
        JOIN branches b ON cs.branch_id = b.branch_id
        {where}
        ORDER BY cs.date DESC
    """)
    if rows:
        df = pd.DataFrame(rows)
        df.columns = ["ID","Branch","Date","Customer","Mobile","Product",
                      "Gross Sales","Received","Pending","Status"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("⬇ Download CSV", df.to_csv(index=False), "sales_report.csv", "text/csv")
    else:
        st.info("No records found.")

# ──────────────────────────────────────────────────────────────────────────────
# PAGE: PENDING PAYMENTS
# ──────────────────────────────────────────────────────────────────────────────
def page_pending():
    st.title("💰 Pending Payments")
    bc = branch_clause()
    rows = run_query(f"""
        SELECT cs.sale_id, b.branch_name, cs.name,
               cs.mobile_number, cs.gross_sales,
               cs.received_amount, cs.pending_amount,
               ROUND(cs.pending_amount/cs.gross_sales*100, 1) AS pending_pct
        FROM customer_sales cs
        JOIN branches b ON cs.branch_id = b.branch_id
        WHERE cs.status='Open' {bc}
        ORDER BY cs.pending_amount DESC
    """)
    if rows:
        df = pd.DataFrame(rows)
        df.columns = ["ID","Branch","Customer","Mobile","Gross","Received","Pending","Pending %"]
        st.dataframe(df, use_container_width=True, hide_index=True)

        total_pending = df["Pending"].sum()
        st.metric("Total Pending", f"₹{total_pending:,.0f}")

        fig = px.bar(df, x="Customer", y="Pending",
                     color="Branch", title="Pending Amount per Customer",
                     labels={"Pending":"Pending Amount (₹)"})
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.success("🎉 No pending payments!")

# ──────────────────────────────────────────────────────────────────────────────
# PAGE: ANALYTICS
# ──────────────────────────────────────────────────────────────────────────────
def page_analytics():
    st.title("📊 Analytics & Insights")
    bc = branch_clause()

    # Monthly trend
    monthly = run_query(f"""
        SELECT DATE_FORMAT(date,'%Y-%m') AS month,
               SUM(gross_sales) AS gross,
               SUM(received_amount) AS received
        FROM customer_sales cs
        WHERE 1=1 {bc}
        GROUP BY month ORDER BY month
    """)
    if monthly:
        df_m = pd.DataFrame(monthly)
        fig = px.line(df_m, x="month", y=["gross","received"],
                      title="Monthly Sales Trend",
                      labels={"value":"Amount (₹)","month":"Month"})
        st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    # Product-wise
    prod = run_query(f"""
        SELECT product_name, COUNT(*) cnt, SUM(gross_sales) total
        FROM customer_sales cs WHERE 1=1 {bc}
        GROUP BY product_name
    """)
    if prod:
        df_p = pd.DataFrame(prod)
        fig2 = px.pie(df_p, names="product_name", values="total",
                      title="Product-wise Revenue Split")
        col1.plotly_chart(fig2, use_container_width=True)

    # Status pie
    st_data = run_query(f"""
        SELECT status, COUNT(*) cnt
        FROM customer_sales cs WHERE 1=1 {bc}
        GROUP BY status
    """)
    if st_data:
        df_s = pd.DataFrame(st_data)
        fig3 = px.pie(df_s, names="status", values="cnt",
                      title="Open vs Closed Sales",
                      color_discrete_map={"Open":"#EF553B","Close":"#00CC96"})
        col2.plotly_chart(fig3, use_container_width=True)

    # Collection efficiency gauge
    kpi = run_query(f"""
        SELECT SUM(gross_sales) g, SUM(received_amount) r
        FROM customer_sales cs WHERE 1=1 {bc}
    """)[0]
    if kpi["g"]:
        eff = round(kpi["r"] / kpi["g"] * 100, 1)
        st.metric("Collection Efficiency", f"{eff}%",
                  delta=f"{eff-100:.1f}% from target" if eff < 100 else "Fully collected!")

# ──────────────────────────────────────────────────────────────────────────────
# PAGE: SQL QUERIES (20 predefined)
# ──────────────────────────────────────────────────────────────────────────────
SQL_QUESTIONS = {
    # BASIC
    "Q1 — All customer sales records": """
        SELECT * FROM customer_sales ORDER BY sale_id""",
    "Q2 — All branches": """
        SELECT * FROM branches""",
    "Q3 — All payment splits": """
        SELECT * FROM payment_splits ORDER BY payment_id""",
    "Q4 — All Open sales": """
        SELECT * FROM customer_sales WHERE status='Open'""",
    "Q5 — Sales from Chennai branch": """
        SELECT cs.* FROM customer_sales cs
        JOIN branches b ON cs.branch_id=b.branch_id
        WHERE b.branch_name='Chennai'""",
    # AGGREGATION
    "Q6 — Total gross sales (all branches)": """
        SELECT SUM(gross_sales) AS total_gross_sales FROM customer_sales""",
    "Q7 — Total received amount": """
        SELECT SUM(received_amount) AS total_received FROM customer_sales""",
    "Q8 — Total pending amount": """
        SELECT SUM(pending_amount) AS total_pending FROM customer_sales""",
    "Q9 — Sales count per branch": """
        SELECT b.branch_name, COUNT(cs.sale_id) AS total_sales
        FROM customer_sales cs
        JOIN branches b ON cs.branch_id=b.branch_id
        GROUP BY b.branch_name ORDER BY total_sales DESC""",
    "Q10 — Average gross sales": """
        SELECT ROUND(AVG(gross_sales),2) AS avg_gross_sales FROM customer_sales""",
    # JOIN
    "Q11 — Sales with branch name": """
        SELECT cs.sale_id, cs.name, b.branch_name, cs.date,
               cs.product_name, cs.gross_sales, cs.status
        FROM customer_sales cs
        JOIN branches b ON cs.branch_id=b.branch_id""",
    "Q12 — Sales with total payment received": """
        SELECT cs.sale_id, cs.name,
               cs.gross_sales, cs.received_amount, cs.pending_amount
        FROM customer_sales cs
        ORDER BY cs.sale_id""",
    "Q13 — Branch-wise total gross sales": """
        SELECT b.branch_name, SUM(cs.gross_sales) AS total_gross
        FROM customer_sales cs
        JOIN branches b ON cs.branch_id=b.branch_id
        GROUP BY b.branch_name ORDER BY total_gross DESC""",
    "Q14 — Sales with payment methods used": """
        SELECT cs.sale_id, cs.name, ps.payment_method,
               ps.amount_paid, ps.payment_date
        FROM customer_sales cs
        JOIN payment_splits ps ON cs.sale_id=ps.sale_id
        ORDER BY cs.sale_id""",
    "Q15 — Sales with branch admin name": """
        SELECT cs.sale_id, cs.name, b.branch_name,
               b.branch_admin_name, cs.gross_sales
        FROM customer_sales cs
        JOIN branches b ON cs.branch_id=b.branch_id""",
    # FINANCIAL
    "Q16 — Sales where pending > ₹5000": """
        SELECT cs.sale_id, cs.name, b.branch_name,
               cs.gross_sales, cs.pending_amount
        FROM customer_sales cs
        JOIN branches b ON cs.branch_id=b.branch_id
        WHERE cs.pending_amount > 5000
        ORDER BY cs.pending_amount DESC""",
    "Q17 — Top 3 highest gross sales": """
        SELECT cs.sale_id, cs.name, b.branch_name, cs.gross_sales
        FROM customer_sales cs
        JOIN branches b ON cs.branch_id=b.branch_id
        ORDER BY cs.gross_sales DESC LIMIT 3""",
    "Q18 — Branch with highest total gross sales": """
        SELECT b.branch_name, SUM(cs.gross_sales) AS total_gross
        FROM customer_sales cs
        JOIN branches b ON cs.branch_id=b.branch_id
        GROUP BY b.branch_name
        ORDER BY total_gross DESC LIMIT 1""",
    "Q19 — Monthly sales summary": """
        SELECT DATE_FORMAT(date,'%Y-%m') AS month,
               COUNT(*) AS num_sales,
               SUM(gross_sales) AS total_gross,
               SUM(received_amount) AS total_received,
               SUM(pending_amount) AS total_pending
        FROM customer_sales
        GROUP BY month ORDER BY month""",
    "Q20 — Payment method-wise total collection": """
        SELECT payment_method,
               COUNT(*) AS transactions,
               SUM(amount_paid) AS total_collected
        FROM payment_splits
        GROUP BY payment_method ORDER BY total_collected DESC"""
}

def page_sql():
    st.title("🔍 SQL Analytical Queries")
    st.info("Select any query below to execute it against the live database.")
    chosen = st.selectbox("Choose a Query", list(SQL_QUESTIONS.keys()))
    sql = SQL_QUESTIONS[chosen].strip()
    st.code(sql, language="sql")
    if st.button("▶ Run Query", type="primary"):
        try:
            rows = run_query(sql)
            if rows:
                df = pd.DataFrame(rows)
                st.success(f"Returned {len(df)} row(s)")
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                st.info("Query returned no results.")
        except Exception as e:
            st.error(f"Query error: {e}")

# ──────────────────────────────────────────────────────────────────────────────
# MAIN ROUTER
# ──────────────────────────────────────────────────────────────────────────────
def main():
    if not st.session_state["logged_in"]:
        login_page()
        return

    page = sidebar()

    if   page == "🏠 Dashboard":       page_dashboard()
    elif page == "➕ Add Sale":         page_add_sale()
    elif page == "💳 Add Payment":      page_add_payment()
    elif page == "📋 Sales Report":     page_sales_report()
    elif page == "💰 Pending Payments": page_pending()
    elif page == "📊 Analytics":        page_analytics()
    elif page == "🔍 SQL Queries":      page_sql()

if __name__ == "__main__":
    main()
