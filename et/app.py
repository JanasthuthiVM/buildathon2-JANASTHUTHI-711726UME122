from datetime import date

import streamlit as st

import database as db

CATEGORIES = {
    "Expense": ["Food", "Travel", "Shopping", "Education", "Bills", "Others"],
    "Income": ["Salary", "Allowance", "Business", "Others"],
}
COLORS = {"Income": "#0f9d76", "Expense": "#e4572e"}

st.set_page_config(page_title="Expense Tracker", page_icon="💰", layout="wide")
db.init_db()


def money(value):
    return f"{'-' if value < 0 else ''}₹{abs(value):,.2f}"


def done(message):
    st.session_state.flash = message
    st.rerun()


def filter_data(df):
    st.sidebar.subheader("Filters")
    low = min(df.date.min().date(), date.today())
    high = max(df.date.max().date(), date.today())
    period = st.sidebar.date_input("Date range (empty means all)", value=(), min_value=low, max_value=high)
    chosen = st.sidebar.multiselect("Categories", sorted(df.category.unique()), placeholder="All categories")
    if len(period) >= 1:
        df = df[df.date.dt.date >= period[0]]
    if len(period) == 2:
        df = df[df.date.dt.date <= period[1]]
    if chosen:
        df = df[df.category.isin(chosen)]
    return df


def summary(df):
    income = df.loc[df.type == "Income", "amount"].sum()
    expense = df.loc[df.type == "Expense", "amount"].sum()
    for col, label, value in zip(st.columns(3), ["Total income", "Total expenses", "Remaining balance"],
                                 [income, expense, income - expense]):
        col.metric(label, money(value), border=True)


def dashboard(df):
    st.title("Dashboard")
    summary(df)
    if df.empty:
        st.info("No transactions to show. Add one, or clear the filters.")
        return
    monthly = df.assign(month=df.date.dt.strftime("%Y-%m")).groupby(["month", "type"], as_index=False).amount.sum()
    spend = monthly[monthly.type == "Expense"]
    spent = df[df.type == "Expense"]

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Monthly spending")
        if spend.empty:
            st.info("No expenses yet.")
        else:
            st.bar_chart(spend, x="month", y="amount", color=COLORS["Expense"],
                         x_label="Month", y_label="Spent (₹)")
    with right:
        st.subheader("Spending by category")
        if spent.empty:
            st.info("No expenses yet.")
        else:
            totals = spent.groupby("category", as_index=False).amount.sum()
            st.bar_chart(totals, x="category", y="amount", horizontal=True, color=COLORS["Expense"],
                         x_label="Spent (₹)", y_label="Category")
    st.subheader("Income and expenses by month")
    trend = monthly.pivot(index="month", columns="type", values="amount").fillna(0)
    st.line_chart(trend, color=[COLORS[kind] for kind in trend.columns], x_label="Month", y_label="₹")


def fields(prefix, row=None):
    """Shared inputs for adding and editing. Returns values when saved, else None."""
    kinds = list(CATEGORIES)
    kind = st.radio("Type", kinds, index=kinds.index(row.type) if row is not None else 0,
                    horizontal=True, key=f"{prefix}_type")
    options = CATEGORIES[kind]
    with st.form(f"{prefix}_form", clear_on_submit=row is None):
        a, b = st.columns(2)
        day = a.date_input("Date", row.date.date() if row is not None else date.today(), key=f"{prefix}_date")
        amount = b.number_input("Amount (₹)", min_value=0.01, step=10.0, format="%.2f",
                                value=float(row.amount) if row is not None else None, key=f"{prefix}_amount")
        category = st.selectbox("Category", options, key=f"{prefix}_category",
                                index=options.index(row.category) if row is not None and row.category in options else 0)
        note = st.text_input("Description", row.description if row is not None else "",
                             max_chars=120, key=f"{prefix}_note")
        if st.form_submit_button("Save transaction", type="primary"):
            if amount is None:
                st.error("Enter an amount greater than zero.")
            else:
                return day, amount, kind, category, note
    return None


def add_page():
    st.title("Add transaction")
    values = fields("add")
    if values:
        db.add(*values)
        done("Transaction saved.")


def history(df):
    st.title("Transaction history")
    if df.empty:
        st.info("No transactions match. Add one, or clear the filters.")
        return
    st.dataframe(df.drop(columns="id"), hide_index=True, column_config={
        "date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
        "amount": st.column_config.NumberColumn("Amount (₹)", format="%.2f"),
        "type": "Type", "category": "Category", "description": "Description"})
    st.download_button("Download CSV", df.drop(columns="id").to_csv(index=False), "transactions.csv", "text/csv")

    st.subheader("Edit or delete")
    rows = df.set_index("id")
    row_id = st.selectbox("Transaction", rows.index.tolist(), format_func=lambda i: (
        f"#{i} | {rows.at[i, 'date']:%d %b %Y} | {rows.at[i, 'category']} | {money(rows.at[i, 'amount'])}"))
    values = fields(f"edit{row_id}", rows.loc[row_id])
    if values:
        db.update(int(row_id), *values)
        done("Changes saved.")
    sure = st.checkbox("I want to delete this transaction", key=f"sure{row_id}")
    if st.button("Delete transaction", disabled=not sure):
        db.delete(int(row_id))
        done("Transaction deleted.")


st.sidebar.title("💰 Expense Tracker")
page = st.sidebar.radio("Go to", ["Dashboard", "Add transaction", "History"])
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

if page == "Add transaction":
    add_page()
else:
    data = db.load()
    if not data.empty:
        data = filter_data(data)
    (dashboard if page == "Dashboard" else history)(data)
