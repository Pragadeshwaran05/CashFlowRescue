import os
from datetime import datetime, date
from models import db, Expense, Staff
from sqlalchemy import func 
from datetime import datetime, date, timedelta
from sqlalchemy import func, extract
from ml.recommendation_engine import predict_recommendations
from functools import wraps
from ml.predict_risk import predict_risk
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    session,
    flash,
    url_for
)
from dotenv import load_dotenv

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from models import (
    db,
    User,
    Customer,
    Product,
    Transaction,
    Expense,
        ExpenseSettings,
 Receivable,
    Payable,
    Order,Staff,CashFlowSettings
)   


# =========================================================
# ENVIRONMENT
# =========================================================

load_dotenv()


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)

app.secret_key = os.getenv(
    "SECRET_KEY",
    "cashflow-rescue-ai-secret"
)


# =========================================================
# NEON DATABASE
# =========================================================

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise RuntimeError(
        "DATABASE_URL is missing from .env"
    )


# Support old postgres:// format
if database_url.startswith("postgres://"):
    database_url = database_url.replace(
        "postgres://",
        "postgresql://",
        1
    )

app.config["SQLALCHEMY_DATABASE_URI"] = database_url

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Neon PostgreSQL connection settings
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_pre_ping": True,
    "pool_recycle": 300,
    "pool_timeout": 30,
}

db.init_app(app)

# =========================================================
# CREATE DATABASE TABLES
# =========================================================

with app.app_context():
    db.create_all()


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    return render_template(
        "home.html"
    )


# =========================================================
# ROLE SELECTION
# =========================================================

@app.route("/role-selection")
def role_selection():

    return render_template(
        "role_selection.html"
    )


# =========================================================
# ADMIN
# =========================================================

# =========================================================
# REAL ADMIN DASHBOARD
# =========================================================
@app.route("/admin")
def admin():

    try:
        # Clear any failed SQLAlchemy transaction
        db.session.rollback()

        # -----------------------------------------
        # CUSTOMERS
        # -----------------------------------------

        customers = Customer.query.order_by(
            Customer.id.desc()
        ).all()

        total_customers = len(customers)


        # -----------------------------------------
        # TRANSACTIONS
        # -----------------------------------------

        transactions = Transaction.query.order_by(
            Transaction.transaction_date.asc(),
            Transaction.id.asc()
        ).all()


        # -----------------------------------------
        # CURRENT MONTH
        # -----------------------------------------

        today = date.today()

        current_month_transactions = [
            t for t in transactions
            if t.transaction_date
            and t.transaction_date.year == today.year
            and t.transaction_date.month == today.month
        ]


        # -----------------------------------------
        # CASH FLOW
        # -----------------------------------------

        total_inflows = sum(
            float(t.amount or 0)
            for t in current_month_transactions
            if str(t.type).lower() == "inflow"
        )

        total_outflows = sum(
            float(t.amount or 0)
            for t in current_month_transactions
            if str(t.type).lower() == "outflow"
        )

        net_cash_flow = (
            total_inflows -
            total_outflows
        )


        # -----------------------------------------
        # RECEIVABLES
        # -----------------------------------------

        try:

            total_receivables = float(
                db.session.query(
                    db.func.coalesce(
                        db.func.sum(
                            Receivable.amount
                        ),
                        0
                    )
                ).filter(
                    Receivable.status != "Paid"
                ).scalar()
                or 0
            )

        except Exception as e:

            print(
                "RECEIVABLE ERROR:",
                e
            )

            db.session.rollback()

            total_receivables = 0.0


        # -----------------------------------------
        # PAYABLES
        # -----------------------------------------

        try:

            total_payables = float(
                db.session.query(
                    db.func.coalesce(
                        db.func.sum(
                            Payable.amount
                        ),
                        0
                    )
                ).filter(
                    Payable.status != "Paid"
                ).scalar()
                or 0
            )

        except Exception as e:

            print(
                "PAYABLE ERROR:",
                e
            )

            db.session.rollback()

            total_payables = 0.0


        # -----------------------------------------
        # COUNTS
        # -----------------------------------------

        try:

            outstanding_receivables_count = (
                Receivable.query
                .filter(
                    Receivable.status != "Paid"
                )
                .count()
            )

        except Exception:

            db.session.rollback()

            outstanding_receivables_count = 0


        try:

            upcoming_payables_count = (
                Payable.query
                .filter(
                    Payable.status != "Paid"
                )
                .count()
            )

        except Exception:

            db.session.rollback()

            upcoming_payables_count = 0


        # -----------------------------------------
        # CASH SETTINGS
        # -----------------------------------------

        opening_balance = 0.0

        try:

            cash_settings = (
                CashFlowSettings.query.first()
            )

            if cash_settings:
                opening_balance = float(
                    cash_settings.opening_balance or 0
                )

        except Exception:

            db.session.rollback()


        # -----------------------------------------
        # CURRENT CASH
        # -----------------------------------------

        current_cash = (
            opening_balance
            + total_inflows
            - total_outflows
        )


        # -----------------------------------------
        # RUNWAY
        # -----------------------------------------

        average_daily_outflow = (
            total_outflows / 30
            if total_outflows > 0
            else 0
        )

        average_daily_inflow = (
            total_inflows / 30
            if total_inflows > 0
            else 0
        )

        daily_cash_burn = max(
            average_daily_outflow
            - average_daily_inflow,
            0
        )

        if daily_cash_burn > 0:

            cash_runway_days = (
                current_cash /
                daily_cash_burn
            )

        else:

            cash_runway_days = 999


        cash_runway_days = max(
            cash_runway_days,
            0
        )


        # -----------------------------------------
        # SIMPLE RISK ENGINE
        # -----------------------------------------

        risk_score = 0

        if net_cash_flow < 0:
            risk_score += 20

        if total_outflows > total_inflows:
            risk_score += 20

        if current_cash <= 0:
            risk_score += 30

        elif current_cash < total_outflows * 0.25:
            risk_score += 25

        elif current_cash < total_outflows * 0.50:
            risk_score += 10

        if cash_runway_days < 7:
            risk_score += 25

        elif cash_runway_days < 15:
            risk_score += 15

        elif cash_runway_days < 30:
            risk_score += 8

        if total_payables > total_receivables:
            risk_score += 10

        risk_score = min(
            risk_score,
            100
        )


        if risk_score >= 60:
            risk_level = "HIGH"

        elif risk_score >= 30:
            risk_level = "MEDIUM"

        else:
            risk_level = "LOW"


        if risk_level == "HIGH":

            risk_message = (
                "Immediate cash-flow attention is recommended."
            )

        elif risk_level == "MEDIUM":

            risk_message = (
                "Organisation cash flow requires monitoring."
            )

        else:

            risk_message = (
                "Organisation cash position is currently stable."
            )


        # -----------------------------------------
        # ML
        # -----------------------------------------

        try:

            ml_prediction = predict_risk(
                income=total_inflows,
                expenses=total_outflows,
                receivables=total_receivables,
                payables=total_payables,
                cash_balance=current_cash
            )

        except Exception as e:

            print(
                "ML ERROR:",
                e
            )

            ml_prediction = None


        # -----------------------------------------
        # RISK INDICATORS
        # -----------------------------------------

        if total_payables > total_receivables:
            payment_pressure = "HIGH"

        elif total_payables > (
            total_receivables * 0.75
        ):
            payment_pressure = "MEDIUM"

        else:
            payment_pressure = "LOW"


        if cash_runway_days < 15:
            runway_status = "HIGH"

        elif cash_runway_days < 30:
            runway_status = "MEDIUM"

        else:
            runway_status = "HEALTHY"


        if total_outflows > total_inflows:
            operating_expense_status = "HIGH"

        elif total_inflows > 0 and (
            total_outflows >
            total_inflows * 0.75
        ):
            operating_expense_status = "MEDIUM"

        else:
            operating_expense_status = "LOW"


        # -----------------------------------------
        # CUSTOMER TABLE
        # -----------------------------------------

        customer_rows = []

        for customer in customers[:10]:

            customer_rows.append({
                "id": customer.id,
                "name": customer.name,
                "email": customer.email,
                "cash_balance": 0,
                "receivables": 0,
                "risk": 0,
                "status": "Healthy"
            })


        # -----------------------------------------
        # CHART DATA
        # -----------------------------------------

        chart_months = []
        chart_inflows = []
        chart_outflows = []

        for offset in range(5, -1, -1):

            year = today.year
            month = today.month - offset

            while month <= 0:

                month += 12
                year -= 1

            month_transactions = [
                t for t in transactions
                if t.transaction_date
                and t.transaction_date.year == year
                and t.transaction_date.month == month
            ]

            month_inflow = sum(
                float(t.amount or 0)
                for t in month_transactions
                if str(t.type).lower() == "inflow"
            )

            month_outflow = sum(
                float(t.amount or 0)
                for t in month_transactions
                if str(t.type).lower() == "outflow"
            )

            chart_months.append(
                datetime(
                    year,
                    month,
                    1
                ).strftime("%b")
            )

            chart_inflows.append(
                round(month_inflow, 2)
            )

            chart_outflows.append(
                round(month_outflow, 2)
            )


        # -----------------------------------------
        # RENDER
        # -----------------------------------------

        return render_template(
            "admin.html",

            customers=customers,
            total_customers=total_customers,

            active_customers=total_customers,
            customers_at_risk=0,

            total_receivables=total_receivables,
            total_payables=total_payables,

            outstanding_receivables_count=(
                outstanding_receivables_count
            ),

            upcoming_payables_count=(
                upcoming_payables_count
            ),

            total_inflows=total_inflows,
            total_outflows=total_outflows,
            net_cash_flow=net_cash_flow,

            current_cash=current_cash,
            opening_balance=opening_balance,

            staff_payroll=0,
            supplier_inventory=0,
            office_utilities=0,
            other_expenses=0,

            risk_score=risk_score,
            risk_level=risk_level,
            risk_message=risk_message,

            ml_prediction=ml_prediction,

            cash_runway_days=cash_runway_days,
            daily_cash_burn=daily_cash_burn,

            chart_months=chart_months,
            chart_inflows=chart_inflows,
            chart_outflows=chart_outflows,

            payment_pressure=payment_pressure,
            concentration_status="LOW",
            runway_status=runway_status,
            operating_expense_status=(
                operating_expense_status
            ),

            customer_rows=customer_rows
        )

    except Exception as e:

        db.session.rollback()

        print(
            "ADMIN DASHBOARD ERROR:",
            e
        )

        return f"""
        <h1>Admin Dashboard Error</h1>
        <pre>{e}</pre>
        """, 500


# =========================================================
# ADMIN CASH FLOW
# =========================================================
# =========================================================
# ADMIN CASH FLOW
# =========================================================
@app.route("/cashflow")
def cashflow():

    # =====================================================
    # FILTER VALUES
    # =====================================================

    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()
    selected_account = request.args.get("account", "").strip()
    selected_category = request.args.get("category", "").strip()
    selected_type = request.args.get("type", "").strip()


    # =====================================================
    # TRANSACTION QUERY
    # =====================================================

    query = Transaction.query


    # =====================================================
    # DATE FILTER
    # =====================================================

    if start_date:
        try:
            start_date_obj = datetime.strptime(
                start_date,
                "%Y-%m-%d"
            ).date()

            query = query.filter(
                Transaction.transaction_date >= start_date_obj
            )

        except ValueError:
            start_date = ""


    if end_date:
        try:
            end_date_obj = datetime.strptime(
                end_date,
                "%Y-%m-%d"
            ).date()

            query = query.filter(
                Transaction.transaction_date <= end_date_obj
            )

        except ValueError:
            end_date = ""


    # =====================================================
    # ACCOUNT FILTER
    # =====================================================

    if selected_account:
        query = query.filter(
            Transaction.account == selected_account
        )


    # =====================================================
    # CATEGORY FILTER
    # =====================================================

    if selected_category:
        query = query.filter(
            Transaction.category == selected_category
        )


    # =====================================================
    # TYPE FILTER
    # =====================================================

    if selected_type in ["Inflow", "Outflow"]:
        query = query.filter(
            Transaction.type == selected_type
        )


    # =====================================================
    # GET TRANSACTIONS
    # =====================================================

    transactions = query.order_by(
        Transaction.transaction_date.desc(),
        Transaction.id.desc()
    ).all()


    # =====================================================
    # CASH FLOW SETTINGS
    # =====================================================

    cash_settings = CashFlowSettings.query.first()

    if not cash_settings:

        cash_settings = CashFlowSettings(
            opening_balance=0,
            manual_inflows=0,
            manual_outflows=0
        )

        db.session.add(cash_settings)
        db.session.commit()


    opening_balance = float(
        cash_settings.opening_balance or 0
    )

    manual_inflows = float(
        cash_settings.manual_inflows or 0
    )


    # =====================================================
    # REAL INFLOWS
    # =====================================================

    transaction_inflows = sum(

        float(transaction.amount or 0)

        for transaction in transactions

        if transaction.type == "Inflow"
    )


    total_inflows = (
        manual_inflows
        + transaction_inflows
    )


    # =====================================================
    # GET VALUES FROM EXPENSE SECTION
    # =====================================================
    #
    # IMPORTANT:
    # We use the SAME expense engine used by
    # expenses.html.
    #
    # This means Supplier & Inventory and
    # Office & Utilities come from the values
    # entered/edited in the Expense section.
    #
    # =====================================================

    expense_engine = calculate_expense_engine()


    # =====================================================
    # STAFF PAYROLL
    # =====================================================

    staff_payroll = float(
        expense_engine.get(
            "staff_payroll",
            0
        ) or 0
    )


    # =====================================================
    # SUPPLIER & INVENTORY
    # =====================================================

    supplier_inventory = float(
        expense_engine.get(
            "supplier_inventory",
            0
        ) or 0
    )


    # =====================================================
    # OFFICE & UTILITIES
    # =====================================================

    office_utilities = float(
        expense_engine.get(
            "office_utilities",
            0
        ) or 0
    )


    # =====================================================
    # OTHER EXPENSES
    # =====================================================

    other_expenses = float(
        expense_engine.get(
            "other_expenses",
            0
        ) or 0
    )


    # =====================================================
    # REAL TOTAL OUTFLOWS
    # =====================================================

    total_outflows = (

        staff_payroll

        + supplier_inventory

        + office_utilities

        + other_expenses
    )


    # =====================================================
    # NET CASH FLOW
    # =====================================================

    net_cash_flow = (

        total_inflows

        - total_outflows
    )


    # =====================================================
    # CLOSING BALANCE
    # =====================================================

    closing_balance = (

        opening_balance

        + net_cash_flow
    )


    # =====================================================
    # ALL TRANSACTIONS
    # =====================================================

    all_transactions = Transaction.query.order_by(
        Transaction.transaction_date.desc(),
        Transaction.id.desc()
    ).all()


    # =====================================================
    # ACCOUNT OPTIONS
    # =====================================================

    accounts = sorted({

        transaction.account

        for transaction in all_transactions

        if transaction.account

    })


    # =====================================================
    # CATEGORY OPTIONS
    # =====================================================

    categories = sorted({

        transaction.category

        for transaction in all_transactions

        if transaction.category

    })


    # =====================================================
    # CATEGORY ANALYTICS
    # =====================================================

    category_data = {}


    for transaction in transactions:

        category = (

            transaction.category

            if transaction.category

            else "Uncategorized"
        )


        if category not in category_data:

            category_data[category] = {

                "inflow": 0,

                "outflow": 0

            }


        amount = float(
            transaction.amount or 0
        )


        if transaction.type == "Inflow":

            category_data[category]["inflow"] += amount

        elif transaction.type == "Outflow":

            category_data[category]["outflow"] += amount


    # =====================================================
    # CATEGORY ROWS
    # =====================================================

    category_rows = []


    for category, values in category_data.items():

        inflow = values["inflow"]

        outflow = values["outflow"]

        net = inflow - outflow


        category_rows.append({

            "category": category,

            "inflow": inflow,

            "outflow": outflow,

            "net": net

        })


    category_rows.sort(

        key=lambda row:
        row["inflow"] + row["outflow"],

        reverse=True
    )


    # =====================================================
    # ACCOUNT ANALYTICS
    # =====================================================

    account_data = {}


    for transaction in transactions:

        account = (

            transaction.account

            if transaction.account

            else "Unspecified"
        )


        if account not in account_data:

            account_data[account] = {

                "inflow": 0,

                "outflow": 0,

                "net": 0

            }


        amount = float(
            transaction.amount or 0
        )


        if transaction.type == "Inflow":

            account_data[account]["inflow"] += amount

            account_data[account]["net"] += amount


        elif transaction.type == "Outflow":

            account_data[account]["outflow"] += amount

            account_data[account]["net"] -= amount


    # =====================================================
    # ACCOUNT ROWS
    # =====================================================

    account_rows = []


    for account, values in account_data.items():

        account_rows.append({

            "account": account,

            "inflow": values["inflow"],

            "outflow": values["outflow"],

            "net": values["net"]

        })


    account_rows.sort(

        key=lambda row:
        abs(row["net"]),

        reverse=True
    )


    # =====================================================
    # TRANSACTION COUNT
    # =====================================================

    transaction_count = len(
        transactions
    )


    # =====================================================
    # INFLOW / OUTFLOW PERCENTAGE
    # =====================================================

    total_activity = (

        total_inflows

        + total_outflows
    )


    if total_activity > 0:

        inflow_percentage = (

            total_inflows

            / total_activity

        ) * 100


        outflow_percentage = (

            total_outflows

            / total_activity

        ) * 100

    else:

        inflow_percentage = 0

        outflow_percentage = 0


    # =====================================================
    # RENDER
    # =====================================================

    return render_template(

        "cashflow.html",

        # Transactions
        transactions=transactions,
        all_transactions=all_transactions,

        # Filters
        accounts=accounts,
        categories=categories,

        selected_account=selected_account,
        selected_category=selected_category,
        selected_type=selected_type,

        start_date=start_date,
        end_date=end_date,

        # Opening balance
        opening_balance=opening_balance,

        # Inflows
        manual_inflows=manual_inflows,
        transaction_inflows=transaction_inflows,
        total_inflows=total_inflows,

        # REAL OUTFLOWS
        staff_payroll=staff_payroll,
        supplier_inventory=supplier_inventory,
        office_utilities=office_utilities,
        other_expenses=other_expenses,

        total_outflows=total_outflows,

        # Cash flow
        net_cash_flow=net_cash_flow,
        closing_balance=closing_balance,

        # Analytics
        category_rows=category_rows,
        account_rows=account_rows,

        transaction_count=transaction_count,

        inflow_percentage=inflow_percentage,
        outflow_percentage=outflow_percentage
    )# =========================================================
# UPDATE CASH FLOW OUTFLOW
# =========================================================

# =========================================================
# RISK & ALERTS
# =========================================================



# =========================================================
# RISK & ALERTS
# =========================================================
# =========================================================
# RISK & ALERTS
# =========================================================
# =========================================================
# RISK & ALERTS
# =========================================================
# =========================================================
# RISK & ALERTS
# =========================================================

# =========================================================
# RISK & ALERTS
# =========================================================

@app.route("/risk-alerts")
def risk_alerts():

    # =====================================================
    # 1. CASH FLOW SETTINGS
    # =====================================================

    cash_settings = CashFlowSettings.query.first()

    if cash_settings:

        opening_balance = float(
            cash_settings.opening_balance or 0
        )

        manual_inflows = float(
            cash_settings.manual_inflows or 0
        )

    else:

        opening_balance = 0.0
        manual_inflows = 0.0


    # =====================================================
    # 2. GET TRANSACTIONS
    # =====================================================

    transactions = Transaction.query.order_by(
        Transaction.transaction_date.asc(),
        Transaction.id.asc()
    ).all()


    # =====================================================
    # 3. TRANSACTION INFLOWS
    # =====================================================

    transaction_inflows = sum(

        float(t.amount or 0)

        for t in transactions

        if str(t.type).lower() == "inflow"
    )


    # =====================================================
    # 4. TRANSACTION OUTFLOWS
    # =====================================================

    transaction_outflows = sum(

        float(t.amount or 0)

        for t in transactions

        if str(t.type).lower() == "outflow"
    )


    # =====================================================
    # 5. EXPENSE ENGINE
    # =====================================================

    expense_engine = calculate_expense_engine()


    staff_payroll = float(
        expense_engine.get(
            "staff_payroll",
            0
        ) or 0
    )


    supplier_inventory = float(
        expense_engine.get(
            "supplier_inventory",
            0
        ) or 0
    )


    office_utilities = float(
        expense_engine.get(
            "office_utilities",
            0
        ) or 0
    )


    other_expenses = float(
        expense_engine.get(
            "other_expenses",
            0
        ) or 0
    )


    # =====================================================
    # 6. TOTAL INFLOWS
    # =====================================================

    total_inflows = (

        manual_inflows

        + transaction_inflows
    )


    # =====================================================
    # 7. EXPENSE TOTAL
    # =====================================================

    expense_outflows = (

        staff_payroll

        + supplier_inventory

        + office_utilities

        + other_expenses
    )


    # =====================================================
    # 8. TOTAL OUTFLOWS
    #
    # Use the higher of:
    #   - Expense Engine total
    #   - Recorded transaction outflows
    #
    # This avoids hiding real recorded cash movements.
    # =====================================================

    total_outflows = max(

        expense_outflows,

        transaction_outflows
    )


    # =====================================================
    # 9. NET CASH FLOW
    # =====================================================

    net_cash_flow = (

        total_inflows

        - total_outflows
    )


    # =====================================================
    # 10. CURRENT CASH
    # =====================================================

    current_cash = (

        opening_balance

        + net_cash_flow
    )


    # =====================================================
    # 11. LIVE RECEIVABLES
    # =====================================================

    receivables = get_total_receivables()


    # =====================================================
    # 12. LIVE PAYABLES
    # =====================================================

    payables = get_total_payables()


    # =====================================================
    # 13. RECEIVABLES DUE WITHIN 30 DAYS
    # =====================================================

    receivables_due_30d = (
        get_receivables_due_soon(30)
    )


    # =====================================================
    # 14. PAYABLES DUE WITHIN 30 DAYS
    # =====================================================

    payables_due_30d = (
        get_payables_due_soon(30)
    )


    # =====================================================
    # 15. MONTHLY → DAILY RATE
    #
    # Since your expense/input values are monthly values,
    # normalize them to a 30-day period.
    # =====================================================

    avg_daily_inflow = (

        total_inflows / 30.0
    )


    avg_daily_outflow = (

        total_outflows / 30.0
    )


    # =====================================================
    # 16. DAILY CASH BURN
    # =====================================================

    daily_cash_burn = max(

        avg_daily_outflow
        - avg_daily_inflow,

        0
    )


    # =====================================================
    # 17. CASH RUNWAY
    # =====================================================

    if daily_cash_burn > 0:

        cash_runway_days = (

            current_cash
            / daily_cash_burn
        )

    elif current_cash > 0 and avg_daily_outflow > 0:

        cash_runway_days = (

            current_cash
            / avg_daily_outflow
        )

    else:

        cash_runway_days = 999.0


    cash_runway_days = max(

        cash_runway_days,

        0
    )


    # =====================================================
    # 18. 30-DAY PROJECTED CASH
    # =====================================================

    projected_30_day_cash = (

        current_cash

        + total_inflows

        - total_outflows
    )


    # =====================================================
    # 19. SHORTAGE WINDOW
    # =====================================================

    if daily_cash_burn > 0:

        if current_cash <= 0:

            shortage_days = 0.0

        else:

            shortage_days = (

                current_cash
                / daily_cash_burn
            )

    else:

        shortage_days = None


    # =====================================================
    # 20. POTENTIAL SHORTAGE AMOUNT
    # =====================================================

    shortage_amount = max(

        -projected_30_day_cash,

        0
    )


    # =====================================================
    # 21. ML RISK MODEL
    # =====================================================

    try:

        ml_prediction = predict_risk(

            income=total_inflows,

            expenses=total_outflows,

            receivables=receivables,

            payables=payables,

            cash_balance=current_cash

        )

    except Exception as e:

        print(
            "RISK MODEL ERROR:",
            e
        )

        ml_prediction = None


    # =====================================================
    # 22. BASE RISK SCORE
    # =====================================================

    risk_score = 0


    # -----------------------------------------------------
    # NEGATIVE NET CASH FLOW
    # -----------------------------------------------------

    if net_cash_flow < 0:

        risk_score += 20


    # -----------------------------------------------------
    # OUTFLOWS > INFLOWS
    # -----------------------------------------------------

    if total_outflows > total_inflows:

        risk_score += 20


    # -----------------------------------------------------
    # CURRENT CASH
    # -----------------------------------------------------

    if current_cash <= 0:

        risk_score += 30

    elif current_cash < total_outflows * 0.25:

        risk_score += 25

    elif current_cash < total_outflows * 0.50:

        risk_score += 10


    # -----------------------------------------------------
    # CASH RUNWAY
    # -----------------------------------------------------

    if cash_runway_days < 7:

        risk_score += 25

    elif cash_runway_days < 15:

        risk_score += 15

    elif cash_runway_days < 30:

        risk_score += 8


    # -----------------------------------------------------
    # UPCOMING PAYMENTS
    # -----------------------------------------------------

    if payables_due_30d > receivables_due_30d:

        risk_score += 10


    # -----------------------------------------------------
    # 30-DAY NEGATIVE POSITION
    # -----------------------------------------------------

    if projected_30_day_cash < 0:

        risk_score += 15


    # -----------------------------------------------------
    # RECEIVABLE COVERAGE
    # -----------------------------------------------------

    if payables > 0:

        payable_coverage = (

            receivables
            / payables
        )

        if payable_coverage < 0.50:

            risk_score += 10


    # -----------------------------------------------------
    # LIMIT
    # -----------------------------------------------------

    risk_score = min(

        risk_score,

        100
    )


    # =====================================================
    # 23. USE ML AS ADDITIONAL SIGNAL
    # =====================================================

    ml_text = str(
        ml_prediction or ""
    ).lower()


    if any(
        word in ml_text
        for word in [
            "high",
            "critical",
            "danger"
        ]
    ):

        risk_score += 10


    elif any(
        word in ml_text
        for word in [
            "medium",
            "moderate"
        ]
    ):

        risk_score += 5


    risk_score = min(

        risk_score,

        100
    )


    # =====================================================
    # 24. FINAL RISK LEVEL
    # =====================================================

    if risk_score >= 60:

        risk_level = "HIGH"

        risk_class = "high"


    elif risk_score >= 30:

        risk_level = "MEDIUM"

        risk_class = "medium"


    else:

        risk_level = "LOW"

        risk_class = "low"


    # =====================================================
    # 25. RISK MESSAGE
    # =====================================================

    if risk_level == "HIGH":

        risk_message = (

            "Immediate attention is recommended. "
            "Current financial conditions indicate "
            "significant liquidity pressure."
        )


    elif risk_level == "MEDIUM":

        risk_message = (

            "Cash pressure is developing. "
            "Preventive action is recommended."
        )


    else:

        risk_message = (

            "Current liquidity position is relatively stable. "
            "Continue monitoring financial activity."
        )


    # =====================================================
    # 26. WHY THIS RISK EXISTS
    # =====================================================

    reasons = []


    if net_cash_flow < 0:

        reasons.append(

            f"Net cash flow is negative by "
            f"₹{abs(net_cash_flow):,.2f}."
        )


    if total_outflows > total_inflows:

        reasons.append(

            f"Outflows exceed inflows by "
            f"₹{total_outflows - total_inflows:,.2f}."
        )


    if receivables > 0:

        reasons.append(

            f"₹{receivables:,.2f} remains "
            "outstanding from customers."
        )


    if payables > 0:

        reasons.append(

            f"₹{payables:,.2f} is currently "
            "owed to suppliers and other payees."
        )


    if payables_due_30d > receivables_due_30d:

        reasons.append(

            "Upcoming payments exceed expected "
            "customer collections within 30 days."
        )


    if cash_runway_days < 30:

        reasons.append(

            f"Current cash runway is approximately "
            f"{cash_runway_days:,.1f} days."
        )


    if supplier_inventory > 0:

        reasons.append(

            f"Supplier & Inventory spending is "
            f"₹{supplier_inventory:,.2f}."
        )


    if office_utilities > 0:

        reasons.append(

            f"Office & Utilities spending is "
            f"₹{office_utilities:,.2f}."
        )


    if staff_payroll > 0:

        payroll_ratio = (

            staff_payroll
            / max(total_outflows, 1)

        ) * 100


        if payroll_ratio >= 40:

            reasons.append(

                f"Payroll represents approximately "
                f"{payroll_ratio:,.1f}% of outflows."
            )


    if not reasons:

        reasons.append(

            "No major cash-risk indicators detected."
        )


    # =====================================================
    # 27. LIVE ALERTS
    # =====================================================

    alerts = []


    # Negative cash

    if current_cash <= 0:

        alerts.append({

            "severity": "critical",

            "title":
                "Cash balance is negative",

            "message":
                "Immediate liquidity action is required."

        })


    # Critical runway

    if cash_runway_days < 7:

        alerts.append({

            "severity": "critical",

            "title":
                "Critical cash runway",

            "message":
                f"Only {cash_runway_days:,.1f} "
                "days of runway remain."

        })


    # Low runway

    elif cash_runway_days < 15:

        alerts.append({

            "severity": "high",

            "title":
                "Low cash runway",

            "message":
                f"Approximately {cash_runway_days:,.1f} "
                "days of runway remain."

        })


    # Outflow pressure

    if total_outflows > total_inflows:

        alerts.append({

            "severity": "high",

            "title":
                "Outflows exceed inflows",

            "message":
                f"Current monthly cash deficit is "
                f"₹{total_outflows - total_inflows:,.2f}."

        })


    # Payable pressure

    if payables_due_30d > receivables_due_30d:

        alerts.append({

            "severity": "high",

            "title":
                "Upcoming payment pressure",

            "message":
                f"₹{payables_due_30d:,.2f} of payables "
                f"may fall due against "
                f"₹{receivables_due_30d:,.2f} "
                "of expected receivables."

        })


    # 30-day shortage

    if projected_30_day_cash < 0:

        alerts.append({

            "severity": "critical",

            "title":
                "30-day shortage risk",

            "message":
                f"Projected cash gap is "
                f"₹{shortage_amount:,.2f}."

        })


    # High supplier pressure

    if supplier_inventory > total_outflows * 0.25:

        alerts.append({

            "severity": "medium",

            "title":
                "High supplier spending",

            "message":
                "Supplier and inventory spending "
                "is a significant outflow driver."

        })


    # =====================================================
    # 28. ML RECOMMENDATION ENGINE
    # =====================================================

    try:

        ml_recommendations = predict_recommendations(

            income=total_inflows,

            expenses=total_outflows,

            receivables=receivables,

            payables=payables,

            cash_balance=current_cash,

            payroll=staff_payroll,

            supplier_cost=supplier_inventory,

            operating_cost=office_utilities

        )

    except Exception as e:

        print(
            "ML RECOMMENDATION ERROR:",
            e
        )

        ml_recommendations = []


    # =====================================================
    # 29. SAFETY FALLBACK
    # =====================================================

    if not ml_recommendations:

        if payables > receivables:

            ml_recommendations = [

                {
                    "action":
                        "NEGOTIATE_SUPPLIER_PAYMENTS",

                    "confidence":
                        85.0
                }

            ]


        elif receivables > 0 and net_cash_flow < 0:

            ml_recommendations = [

                {
                    "action":
                        "COLLECT_RECEIVABLES",

                    "confidence":
                        82.0
                },

                {
                    "action":
                        "REDUCE_DISCRETIONARY_EXPENSES",

                    "confidence":
                        78.0
                }

            ]


        elif net_cash_flow < 0:

            ml_recommendations = [

                {
                    "action":
                        "REDUCE_DISCRETIONARY_EXPENSES",

                    "confidence":
                        90.0
                }

            ]


        else:

            ml_recommendations = [

                {
                    "action":
                        "PROTECT_PAYROLL",

                    "confidence":
                        70.0
                }

            ]


    # =====================================================
    # 30. CONVERT ML ACTIONS TO HUMAN RECOMMENDATIONS
    # =====================================================

    recommendations = []


    for index, item in enumerate(

        ml_recommendations,

        start=1

    ):

        action = item.get(
            "action",
            ""
        )


        confidence = float(
            item.get(
                "confidence",
                0
            )
        )


        # -------------------------------------------------
        # COLLECTION
        # -------------------------------------------------

        if action == "COLLECT_RECEIVABLES":

            recommendations.append({

                "number":
                    index,

                "title":
                    "Accelerate customer collections",

                "reason":
                    f"₹{receivables:,.2f} "
                    "is currently outstanding.",

                "action":
                    "Prioritize overdue invoices and "
                    "contact customers for faster payment.",

                "impact":
                    f"Potential cash recovery up to "
                    f"₹{receivables:,.2f}.",

                "confidence":
                    confidence

            })


        # -------------------------------------------------
        # SUPPLIER
        # -------------------------------------------------

        elif action == "NEGOTIATE_SUPPLIER_PAYMENTS":

            recommendations.append({

                "number":
                    index,

                "title":
                    "Renegotiate supplier payment terms",

                "reason":
                    f"₹{payables:,.2f} is owed to "
                    "suppliers and other payees.",

                "action":
                    "Request longer payment terms and "
                    "prioritize essential suppliers.",

                "impact":
                    "Preserve near-term working capital.",

                "confidence":
                    confidence

            })


        # -------------------------------------------------
        # DISCRETIONARY EXPENSES
        # -------------------------------------------------

        elif action == "REDUCE_DISCRETIONARY_EXPENSES":

            recommendations.append({

                "number":
                    index,

                "title":
                    "Reduce discretionary spending",

                "reason":
                    f"Outflows exceed inflows by "
                    f"₹{max(total_outflows - total_inflows, 0):,.2f}.",

                "action":
                    "Delay non-essential purchases and "
                    "remove avoidable expenses.",

                "impact":
                    "Lower monthly cash burn.",

                "confidence":
                    confidence

            })


        # -------------------------------------------------
        # PAYROLL
        # -------------------------------------------------

        elif action == "PROTECT_PAYROLL":

            recommendations.append({

                "number":
                    index,

                "title":
                    "Protect the payroll reserve",

                "reason":
                    f"Monthly payroll is "
                    f"₹{staff_payroll:,.2f}.",

                "action":
                    "Reserve payroll cash before "
                    "discretionary commitments.",

                "impact":
                    "Protect essential salary obligations.",

                "confidence":
                    confidence

            })


        # -------------------------------------------------
        # OPERATING COSTS
        # -------------------------------------------------

        elif action == "REDUCE_OPERATING_COSTS":

            recommendations.append({

                "number":
                    index,

                "title":
                    "Reduce recurring operating costs",

                "reason":
                    f"Office & Utilities currently cost "
                    f"₹{office_utilities:,.2f}.",

                "action":
                    "Review rent, utilities, maintenance "
                    "and recurring services.",

                "impact":
                    "Reduce recurring monthly cash burn.",

                "confidence":
                    confidence

            })


    # =====================================================
    # 31. FINAL FALLBACK
    # =====================================================

    if not recommendations:

        recommendations.append({

            "number":
                1,

            "title":
                "Maintain cash discipline",

            "reason":
                "No immediate intervention was selected "
                "by the recommendation engine.",

            "action":
                "Continue monitoring cash inflows, "
                "outflows, receivables and payables.",

            "impact":
                "Maintain financial stability.",

            "confidence":
                70.0

        })


    # =====================================================
    # 32. RENDER
    # =====================================================

    return render_template(

        "risk_alerts.html",

        # Risk
        risk_score=risk_score,
        risk_level=risk_level,
        risk_class=risk_class,
        risk_message=risk_message,

        ml_prediction=ml_prediction,

        # Cash
        current_cash=current_cash,
        opening_balance=opening_balance,

        # Inflows
        total_inflows=total_inflows,
        transaction_inflows=transaction_inflows,

        # Outflows
        total_outflows=total_outflows,
        transaction_outflows=transaction_outflows,

        # Expense breakdown
        staff_payroll=staff_payroll,
        supplier_inventory=supplier_inventory,
        office_utilities=office_utilities,
        other_expenses=other_expenses,

        # Net
        net_cash_flow=net_cash_flow,

        # Runway
        avg_daily_inflow=avg_daily_inflow,
        avg_daily_outflow=avg_daily_outflow,
        daily_cash_burn=daily_cash_burn,
        cash_runway_days=cash_runway_days,

        # Shortage
        shortage_days=shortage_days,
        shortage_amount=shortage_amount,
        projected_30_day_cash=projected_30_day_cash,

        # Receivables
        receivables=receivables,
        receivables_due_30d=receivables_due_30d,

        # Payables
        payables=payables,
        payables_due_30d=payables_due_30d,

        # Explanation
        reasons=reasons,

        # Alerts
        alerts=alerts,

        # ML recommendations
        recommendations=recommendations

    )

# =========================================================
# CUSTOMER LOGIN PROTECTION
# =========================================================

def customer_required(view_function):

    @wraps(view_function)
    def wrapped_view(*args, **kwargs):

        customer_id = session.get("customer_id")

        if not customer_id:

            flash(
                "Please login as a customer first.",
                "error"
            )

            return redirect(
                url_for("customer_login")
            )

        customer = Customer.query.get(
            customer_id
        )

        if not customer:

            session.pop(
                "customer_id",
                None
            )

            session.pop(
                "customer_name",
                None
            )

            session.pop(
                "customer_email",
                None
            )

            flash(
                "Your customer session is no longer valid.",
                "error"
            )

            return redirect(
                url_for("customer_login")
            )

        return view_function(
            *args,
            **kwargs
        )

    return wrapped_view


# =========================================================
# CUSTOMERS
# =========================================================

# =========================================================
# CUSTOMERS
# =========================================================

@app.route("/customers")
def customers():

    today = date.today()

    # ---------------------------------------------------------
    # REAL CUSTOMERS
    # ---------------------------------------------------------

    customer_list = (
        Customer.query
        .order_by(Customer.id.desc())
        .all()
    )

    total_customers = len(customer_list)


    # ---------------------------------------------------------
    # REAL RECEIVABLES
    # ---------------------------------------------------------

    receivables = (
        Receivable.query
        .order_by(
            Receivable.due_date.asc()
        )
        .all()
    )


    # ---------------------------------------------------------
    # TOTAL INVOICED
    # ---------------------------------------------------------

    total_invoiced = sum(
        float(r.amount or 0)
        for r in receivables
    )


    # ---------------------------------------------------------
    # TOTAL OUTSTANDING
    # ---------------------------------------------------------

    total_receivables = sum(
        float(r.amount or 0)
        for r in receivables
        if str(r.status).lower() != "paid"
    )


    # ---------------------------------------------------------
    # OVERDUE
    # ---------------------------------------------------------

    overdue_receivables = [

        r
        for r in receivables

        if (
            str(r.status).lower() != "paid"
            and r.due_date
            and r.due_date < today
        )

    ]


    overdue_amount = sum(
        float(r.amount or 0)
        for r in overdue_receivables
    )


    overdue_count = len(
        overdue_receivables
    )


    # ---------------------------------------------------------
    # PAID AMOUNT
    # ---------------------------------------------------------

    paid_amount = sum(
        float(r.amount or 0)
        for r in receivables
        if str(r.status).lower() == "paid"
    )


    # ---------------------------------------------------------
    # COLLECTION RATE
    # ---------------------------------------------------------

    if total_invoiced > 0:

        collection_rate = (
            paid_amount /
            total_invoiced
        ) * 100

    else:

        collection_rate = 0


    # ---------------------------------------------------------
    # CUSTOMER ROWS
    # ---------------------------------------------------------

    customer_rows = []

    for customer in customer_list:

        customer_receivables = [
            r
            for r in receivables
            if (
                getattr(r, "customer_id", None)
                == customer.id
            )
        ]


        # Amount invoiced for customer
        total_customer_invoiced = sum(
            float(r.amount or 0)
            for r in customer_receivables
        )


        # Outstanding
        customer_outstanding = sum(
            float(r.amount or 0)
            for r in customer_receivables
            if str(r.status).lower() != "paid"
        )


        # Overdue
        customer_overdue = sum(
            float(r.amount or 0)
            for r in customer_receivables
            if (
                str(r.status).lower() != "paid"
                and r.due_date
                and r.due_date < today
            )
        )


        # Last payment date
        paid_items = [
            r
            for r in customer_receivables
            if str(r.status).lower() == "paid"
        ]


        last_payment = None

        if paid_items:

            paid_items.sort(
                key=lambda r: r.due_date or date.min,
                reverse=True
            )

            last_payment = paid_items[0].due_date


        # Status
        if customer_overdue > 0:

            customer_status = "Overdue"

        elif customer_outstanding > 0:

            customer_status = "Pending"

        else:

            customer_status = "Paid"


        customer_rows.append({

            "id": customer.id,

            "name": customer.name,

            "email": customer.email,

            "phone": getattr(
                customer,
                "phone",
                ""
            ) or "",

            "company_name": getattr(
                customer,
                "company_name",
                ""
            ) or "",

            "total_invoiced":
                total_customer_invoiced,

            "outstanding":
                customer_outstanding,

            "overdue":
                customer_overdue,

            "last_payment":
                last_payment,

            "status":
                customer_status

        })


    # ---------------------------------------------------------
    # AI INSIGHT
    # ---------------------------------------------------------

    attention_customers = [

        row
        for row in customer_rows
        if row["overdue"] > 0

    ]


    attention_count = len(
        attention_customers
    )


    if attention_customers:

        highest_risk_customer = max(
            attention_customers,
            key=lambda row: row["overdue"]
        )

        ai_insight = (
            f'{attention_count} customer'
            f'{"s" if attention_count != 1 else ""} '
            f'may require collection attention.'
        )

        ai_detail = (
            f'{highest_risk_customer["name"]} '
            f'has the highest overdue amount of '
            f'₹{highest_risk_customer["overdue"]:,.2f}.'
        )

    else:

        ai_insight = (
            "No customers currently require "
            "overdue collection attention."
        )

        ai_detail = (
            "All customer receivables are currently "
            "within their payment status."
        )


    # ---------------------------------------------------------
    # RENDER
    # ---------------------------------------------------------

    return render_template(

        "customers.html",

        customers=customer_list,

        customer_rows=customer_rows,

        total_customers=total_customers,

        total_invoiced=total_invoiced,

        total_receivables=total_receivables,

        overdue_amount=overdue_amount,

        overdue_count=overdue_count,

        paid_amount=paid_amount,

        collection_rate=collection_rate,

        attention_count=attention_count,

        ai_insight=ai_insight,

        ai_detail=ai_detail

    )


# =========================================================
# EXPENSES
# =========================================================



# =========================================================
# AI RESCUE PLAN
# =========================================================
# =========================================================
# AI RESCUE PLAN
# =========================================================

@app.route("/ai-rescue")
def ai_rescue():

    # =====================================================
    # 1. CASH FLOW SETTINGS
    # =====================================================

    cash_settings = CashFlowSettings.query.first()

    if cash_settings:

        opening_balance = float(
            cash_settings.opening_balance or 0
        )

        manual_inflows = float(
            cash_settings.manual_inflows or 0
        )

    else:

        opening_balance = 0.0
        manual_inflows = 0.0


    # =====================================================
    # 2. TRANSACTIONS
    # =====================================================

    transactions = Transaction.query.order_by(
        Transaction.transaction_date.asc(),
        Transaction.id.asc()
    ).all()


    transaction_inflows = sum(
        float(t.amount or 0)
        for t in transactions
        if str(t.type).lower() == "inflow"
    )


    transaction_outflows = sum(
        float(t.amount or 0)
        for t in transactions
        if str(t.type).lower() == "outflow"
    )


    # =====================================================
    # 3. EXPENSE ENGINE
    # =====================================================

    expense_engine = calculate_expense_engine()


    staff_payroll = float(
        expense_engine.get(
            "staff_payroll",
            0
        ) or 0
    )


    supplier_inventory = float(
        expense_engine.get(
            "supplier_inventory",
            0
        ) or 0
    )


    office_utilities = float(
        expense_engine.get(
            "office_utilities",
            0
        ) or 0
    )


    other_expenses = float(
        expense_engine.get(
            "other_expenses",
            0
        ) or 0
    )


    # =====================================================
    # 4. TOTAL INFLOWS
    # =====================================================

    total_inflows = (
        manual_inflows
        + transaction_inflows
    )


    # =====================================================
    # 5. TOTAL EXPENSE OUTFLOWS
    # =====================================================

    expense_outflows = (
        staff_payroll
        + supplier_inventory
        + office_utilities
        + other_expenses
    )


    # =====================================================
    # 6. TOTAL OUTFLOWS
    # =====================================================

    total_outflows = max(
        expense_outflows,
        transaction_outflows
    )


    # =====================================================
    # 7. NET CASH FLOW
    # =====================================================

    net_cash_flow = (
        total_inflows
        - total_outflows
    )


    # =====================================================
    # 8. CURRENT CASH
    # =====================================================

    current_cash = (
        opening_balance
        + net_cash_flow
    )


    # =====================================================
    # 9. RECEIVABLES
    # =====================================================

    receivables = get_total_receivables()


    # =====================================================
    # 10. PAYABLES
    # =====================================================

    payables = get_total_payables()


    # =====================================================
    # 11. RECEIVABLES DUE SOON
    # =====================================================

    receivables_due_30d = (
        get_receivables_due_soon(30)
    )


    # =====================================================
    # 12. PAYABLES DUE SOON
    # =====================================================

    payables_due_30d = (
        get_payables_due_soon(30)
    )


    # =====================================================
    # 13. DAILY INFLOW / OUTFLOW
    # =====================================================

    avg_daily_inflow = (
        total_inflows / 30.0
    )


    avg_daily_outflow = (
        total_outflows / 30.0
    )


    # =====================================================
    # 14. DAILY CASH BURN
    # =====================================================

    daily_cash_burn = max(
        avg_daily_outflow
        - avg_daily_inflow,
        0
    )


    # =====================================================
    # 15. CASH RUNWAY
    # =====================================================

    if daily_cash_burn > 0:

        cash_runway_days = (
            current_cash
            / daily_cash_burn
        )

    elif avg_daily_outflow > 0:

        cash_runway_days = (
            current_cash
            / avg_daily_outflow
        )

    else:

        cash_runway_days = 999.0


    cash_runway_days = max(
        cash_runway_days,
        0
    )


    # =====================================================
    # 16. SHORTAGE DAYS
    # =====================================================

    if daily_cash_burn > 0:

        if current_cash <= 0:

            shortage_days = 0.0

        else:

            shortage_days = (
                current_cash
                / daily_cash_burn
            )

    else:

        shortage_days = None


    # =====================================================
    # 17. 30-DAY CASH PROJECTION
    # =====================================================

    projected_30_day_cash = (
        current_cash
        + total_inflows
        - total_outflows
    )


    # =====================================================
    # 18. PROJECTED SHORTAGE AMOUNT
    # =====================================================

    shortage_amount = max(
        -projected_30_day_cash,
        0
    )


    # =====================================================
    # 19. RISK SCORE
    # =====================================================

    risk_score = 0


    # Negative net cash flow

    if net_cash_flow < 0:

        risk_score += 20


    # Outflows greater than inflows

    if total_outflows > total_inflows:

        risk_score += 20


    # Current cash

    if current_cash <= 0:

        risk_score += 30

    elif current_cash < total_outflows * 0.25:

        risk_score += 25

    elif current_cash < total_outflows * 0.50:

        risk_score += 10


    # Cash runway

    if cash_runway_days < 7:

        risk_score += 25

    elif cash_runway_days < 15:

        risk_score += 15

    elif cash_runway_days < 30:

        risk_score += 8


    # Payables pressure

    if payables_due_30d > receivables_due_30d:

        risk_score += 10


    # Negative 30-day projection

    if projected_30_day_cash < 0:

        risk_score += 15


    # Receivables coverage

    if payables > 0:

        coverage = (
            receivables / payables
        )

        if coverage < 0.50:

            risk_score += 10


    risk_score = min(
        risk_score,
        100
    )


    # =====================================================
    # 20. RISK LEVEL
    # =====================================================

    if risk_score >= 60:

        risk_level = "HIGH"
        risk_class = "high"

    elif risk_score >= 30:

        risk_level = "MEDIUM"
        risk_class = "medium"

    else:

        risk_level = "LOW"
        risk_class = "low"


    # =====================================================
    # 21. RISK MESSAGE
    # =====================================================

    if risk_level == "HIGH":

        risk_message = (
            "Immediate attention is recommended. "
            "Current financial conditions indicate "
            "significant liquidity pressure."
        )

    elif risk_level == "MEDIUM":

        risk_message = (
            "Cash pressure is developing. "
            "Preventive action is recommended."
        )

    else:

        risk_message = (
            "Current liquidity position is relatively stable. "
            "Continue monitoring financial activity."
        )


    # =====================================================
    # 22. ML RECOMMENDATION ENGINE
    # =====================================================

    try:

        ml_recommendations = predict_recommendations(

            income=total_inflows,

            expenses=total_outflows,

            receivables=receivables,

            payables=payables,

            cash_balance=current_cash,

            payroll=staff_payroll,

            supplier_cost=supplier_inventory,

            operating_cost=office_utilities

        )

    except Exception as e:

        print(
            "AI RESCUE ML ERROR:",
            e
        )

        ml_recommendations = []


    # =====================================================
    # 23. FALLBACK RECOMMENDATIONS
    # =====================================================

    if not ml_recommendations:

        if payables > receivables:

            ml_recommendations = [

                {
                    "action":
                        "NEGOTIATE_SUPPLIER_PAYMENTS",

                    "confidence":
                        85.0
                }

            ]

        elif receivables > 0 and net_cash_flow < 0:

            ml_recommendations = [

                {
                    "action":
                        "COLLECT_RECEIVABLES",

                    "confidence":
                        82.0
                },

                {
                    "action":
                        "REDUCE_DISCRETIONARY_EXPENSES",

                    "confidence":
                        78.0
                }

            ]

        elif net_cash_flow < 0:

            ml_recommendations = [

                {
                    "action":
                        "REDUCE_DISCRETIONARY_EXPENSES",

                    "confidence":
                        90.0
                }

            ]

        else:

            ml_recommendations = [

                {
                    "action":
                        "PROTECT_PAYROLL",

                    "confidence":
                        70.0
                }

            ]


    # =====================================================
    # 24. BUILD RESCUE PLAN
    # =====================================================

    recommendations = []


    for item in ml_recommendations:

        action = item.get(
            "action",
            ""
        )

        confidence = float(
            item.get(
                "confidence",
                0
            )
        )


        # -------------------------------------------------
        # CUSTOMER COLLECTION
        # -------------------------------------------------

        if action == "COLLECT_RECEIVABLES":

            recommendations.append({

                "title":
                    "Accelerate customer collections",

                "reason":
                    f"₹{receivables:,.2f} remains "
                    "outstanding from customers.",

                "action":
                    "Prioritize overdue invoices and "
                    "follow up with customers for faster payment.",

                "impact":
                    f"Potential recovery up to "
                    f"₹{receivables:,.2f}.",

                "confidence":
                    confidence

            })


        # -------------------------------------------------
        # SUPPLIER PAYMENT
        # -------------------------------------------------

        elif action == "NEGOTIATE_SUPPLIER_PAYMENTS":

            recommendations.append({

                "title":
                    "Renegotiate supplier payment terms",

                "reason":
                    f"₹{payables:,.2f} is currently owed "
                    "to suppliers and other payees.",

                "action":
                    "Request longer payment terms and "
                    "prioritize essential supplier payments.",

                "impact":
                    f"Potential near-term preservation of "
                    f"₹{payables_due_30d:,.2f}.",

                "confidence":
                    confidence

            })


        # -------------------------------------------------
        # EXPENSE REDUCTION
        # -------------------------------------------------

        elif action == "REDUCE_DISCRETIONARY_EXPENSES":

            reduction_target = (
                total_outflows * 0.10
            )


            recommendations.append({

                "title":
                    "Reduce discretionary spending",

                "reason":
                    f"Outflows exceed inflows by "
                    f"₹{max(total_outflows - total_inflows, 0):,.2f}.",

                "action":
                    "Delay non-essential purchases and "
                    "remove avoidable expenses.",

                "impact":
                    f"Example saving target: "
                    f"₹{reduction_target:,.2f} per month.",

                "confidence":
                    confidence

            })


        # -------------------------------------------------
        # PAYROLL
        # -------------------------------------------------

        elif action == "PROTECT_PAYROLL":

            recommendations.append({

                "title":
                    "Protect the payroll reserve",

                "reason":
                    f"Monthly payroll is "
                    f"₹{staff_payroll:,.2f}.",

                "action":
                    "Reserve payroll cash before "
                    "discretionary commitments.",

                "impact":
                    "Protect essential salary obligations.",

                "confidence":
                    confidence

            })


        # -------------------------------------------------
        # OPERATING COST
        # -------------------------------------------------

        elif action == "REDUCE_OPERATING_COSTS":

            recommendations.append({

                "title":
                    "Reduce recurring operating costs",

                "reason":
                    f"Office & Utilities cost "
                    f"₹{office_utilities:,.2f}.",

                "action":
                    "Review rent, utilities, maintenance "
                    "and recurring services.",

                "impact":
                    "Reduce recurring monthly cash burn.",

                "confidence":
                    confidence

            })


    # =====================================================
    # 25. GUARANTEED FALLBACK
    # =====================================================

    if not recommendations:

        recommendations.append({

            "title":
                "Protect available liquidity",

            "reason":
                f"Current cash balance is "
                f"₹{current_cash:,.2f}.",

            "action":
                "Prioritize essential payments and "
                "monitor the cash position closely.",

            "impact":
                "Preserve short-term liquidity.",

            "confidence":
                75.0

        })


    # =====================================================
    # 26. RENDER AI RESCUE PAGE
    # =====================================================

    return render_template(

        "ai_rescue.html",


        # -------------------------------------------------
        # RISK
        # -------------------------------------------------

        risk_score=risk_score,

        risk_level=risk_level,

        risk_class=risk_class,

        risk_message=risk_message,


        # -------------------------------------------------
        # CASH
        # -------------------------------------------------

        current_cash=current_cash,

        opening_balance=opening_balance,


        # -------------------------------------------------
        # CASH FLOW
        # -------------------------------------------------

        total_inflows=total_inflows,

        total_outflows=total_outflows,

        transaction_inflows=transaction_inflows,

        transaction_outflows=transaction_outflows,

        net_cash_flow=net_cash_flow,


        # -------------------------------------------------
        # DAILY METRICS
        # -------------------------------------------------

        avg_daily_inflow=avg_daily_inflow,

        avg_daily_outflow=avg_daily_outflow,

        daily_cash_burn=daily_cash_burn,

        cash_runway_days=cash_runway_days,


        # -------------------------------------------------
        # SHORTAGE
        # -------------------------------------------------

        shortage_days=shortage_days,

        shortage_amount=shortage_amount,

        projected_30_day_cash=projected_30_day_cash,


        # -------------------------------------------------
        # RECEIVABLES
        # -------------------------------------------------

        receivables=receivables,

        receivables_due_30d=receivables_due_30d,


        # -------------------------------------------------
        # PAYABLES
        # -------------------------------------------------

        payables=payables,

        payables_due_30d=payables_due_30d,


        # -------------------------------------------------
        # EXPENSE BREAKDOWN
        # -------------------------------------------------

        staff_payroll=staff_payroll,

        supplier_inventory=supplier_inventory,

        office_utilities=office_utilities,

        other_expenses=other_expenses,


        # -------------------------------------------------
        # ML
        # -------------------------------------------------

        ml_recommendations=ml_recommendations,

        recommendations=recommendations

    )


@app.route("/cashflow/settings", methods=["POST"])
def update_cashflow_settings():

    opening_balance = request.form.get(
        "opening_balance", "0"
    ).strip()

    manual_inflows = request.form.get(
        "manual_inflows", "0"
    ).strip()

    manual_outflows = request.form.get(
        "manual_outflows", "0"
    ).strip()

    try:
        opening_balance = float(opening_balance)
        manual_inflows = float(manual_inflows)
        manual_outflows = float(manual_outflows)

        if opening_balance < 0:
            raise ValueError

        if manual_inflows < 0:
            raise ValueError

        if manual_outflows < 0:
            raise ValueError

    except (ValueError, TypeError):
        flash(
            "Please enter valid positive amounts.",
            "error"
        )
        return redirect(url_for("cashflow"))

    settings = CashFlowSettings.query.first()

    if settings:
        settings.opening_balance = opening_balance
        settings.manual_inflows = manual_inflows
        settings.manual_outflows = manual_outflows

    else:
        settings = CashFlowSettings(
            opening_balance=opening_balance,
            manual_inflows=manual_inflows,
            manual_outflows=manual_outflows
        )

        db.session.add(settings)

    db.session.commit()

    flash(
        "Cash flow settings updated successfully.",
        "success"
    )

    return redirect(url_for("cashflow"))

# =========================================================
# UPDATE OUTFLOW
# =========================================================

@app.route("/cashflow/outflow/update", methods=["POST"])
def update_outflow():

    category = request.form.get(
        "category",
        ""
    ).strip()

    amount = request.form.get(
        "amount",
        ""
    ).strip()


    allowed_categories = [
        "Supplier & Inventory",
        "Office & Utilities",
        "Other Expenses"
    ]


    if category not in allowed_categories:

        flash(
            "Invalid outflow category.",
            "error"
        )

        return redirect(
            url_for("cashflow")
        )


    try:

        amount = float(amount)

        if amount < 0:
            raise ValueError

    except (ValueError, TypeError):

        flash(
            "Please enter a valid amount.",
            "error"
        )

        return redirect(
            url_for("cashflow")
        )


    today = date.today()

    month_start = today.replace(
        day=1
    )


    # Find latest record for category

    expense = Expense.query.filter(

        Expense.category == category,

        Expense.expense_date >= month_start,

        Expense.expense_date <= today

    ).order_by(

        Expense.expense_date.desc(),

        Expense.id.desc()

    ).first()


    # Update existing record

    if expense:

        expense.amount = amount


    # Create new record

    else:

        expense = Expense(

            category=category,

            expense_type="One-time",

            amount=amount,

            description=category,

            expense_date=today

        )

        db.session.add(expense)


    try:

        db.session.commit()

        flash(
            f"{category} updated successfully.",
            "success"
        )

    except Exception as e:

        db.session.rollback()

        print(
            "OUTFLOW UPDATE ERROR:",
            e
        )

        flash(
            "Unable to update outflow.",
            "error"
        )


    return redirect(
        url_for("cashflow")
    )

# =========================================================
# WHAT-IF SIMULATOR
# =========================================================

@app.route("/what-if")
def what_if():

    return render_template(
        "what_if.html"
    )


# =========================================================
# CUSTOMER DASHBOARD
# =========================================================
# =========================================================
# CUSTOMER DASHBOARD
# =========================================================

# =========================================================
# CUSTOMER BALANCE
# =========================================================

@app.route("/customer-balance")
def customer_balance():

    customer_id = session.get("customer_id")

    if not customer_id:
        return redirect(
            url_for("customer_login")
        )

    customer = Customer.query.get(
        customer_id
    )

    if not customer:
        session.clear()

        flash(
            "Customer account not found.",
            "error"
        )

        return redirect(
            url_for("customer_login")
        )

    return render_template(
        "customer_balance.html",
        customer=customer
    )
# =========================================================
# CUSTOMER DASHBOARD
# =========================================================

@app.route("/customer-dashboard")
@customer_required
def customer_dashboard():

    customer_id = session.get("customer_id")

    if not customer_id:
        return redirect(
            url_for("customer_login")
        )

    customer = Customer.query.get(
        customer_id
    )

    if not customer:
        session.clear()

        flash(
            "Customer account not found.",
            "error"
        )

        return redirect(
            url_for("customer_login")
        )

    return render_template(
        "customer_dashboard.html",
        customer=customer
    )
# =========================================================
# CUSTOMER LOGIN
# =========================================================
# =========================================================
# CUSTOMER LOGIN - STEP 3
# =========================================================

@app.route(
    "/customer-login",
    methods=["GET", "POST"]
)

def customer_login():

    if request.method == "POST":

        # -----------------------------------------
        # GET FORM VALUES
        # -----------------------------------------

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )


        # -----------------------------------------
        # VALIDATION
        # -----------------------------------------

        if not email or not password:

            flash(
                "Email and password are required.",
                "error"
            )

            return redirect(
                url_for("customer_login")
            )


        # -----------------------------------------
        # FIND CUSTOMER
        # -----------------------------------------

        customer = Customer.query.filter_by(
            email=email
        ).first()


        # -----------------------------------------
        # VERIFY PASSWORD
        # -----------------------------------------

        if customer and check_password_hash(
            customer.password,
            password
        ):

            # -------------------------------------
            # CLEAR OLD CUSTOMER SESSION
            # -------------------------------------

            session.pop(
                "customer_id",
                None
            )

            session.pop(
                "customer_name",
                None
            )

            session.pop(
                "customer_email",
                None
            )


            # -------------------------------------
            # CREATE CUSTOMER SESSION
            # -------------------------------------

            session["customer_id"] = customer.id

            session["customer_name"] = customer.name

            session["customer_email"] = customer.email


            # -------------------------------------
            # LOGIN SUCCESS
            # -------------------------------------

            flash(
                f"Welcome back, {customer.name}!",
                "success"
            )

            return redirect(
                url_for("customer_dashboard")
            )


        # -----------------------------------------
        # LOGIN FAILED
        # -----------------------------------------

        flash(
            "Invalid customer email or password.",
            "error"
        )

        return redirect(
            url_for("customer_login")
        )


    # ---------------------------------------------
    # SHOW LOGIN PAGE
    # ---------------------------------------------

    return render_template(
        "customer_login.html"
    )


# =========================================================
# CUSTOMER REGISTER
# =========================================================
# =========================================================
# CUSTOMER REGISTER - STEP 4
# =========================================================

@app.route(
    "/customer-register",
    methods=["GET", "POST"]
)
def customer_register():

    if request.method == "POST":

        # -----------------------------------------
        # GET FORM VALUES
        # -----------------------------------------

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        company_name = request.form.get(
            "company_name",
            ""
        ).strip()


        # -----------------------------------------
        # VALIDATION
        # -----------------------------------------

        if not name or not email or not password:

            flash(
                "Name, email and password are required.",
                "error"
            )

            return redirect(
                url_for("customer_register")
            )


        # -----------------------------------------
        # PASSWORD VALIDATION
        # -----------------------------------------

        if len(password) < 6:

            flash(
                "Password must contain at least 6 characters.",
                "error"
            )

            return redirect(
                url_for("customer_register")
            )


        # -----------------------------------------
        # CHECK EXISTING EMAIL
        # -----------------------------------------

        existing_customer = Customer.query.filter_by(
            email=email
        ).first()


        if existing_customer:

            flash(
                "An account with this email already exists. "
                "Please login.",
                "error"
            )

            return redirect(
                url_for("customer_login")
            )


        # -----------------------------------------
        # CREATE CUSTOMER
        # -----------------------------------------

        customer = Customer(

            name=name,

            email=email,

            password=generate_password_hash(
                password
            ),

            phone=phone,

            company_name=company_name

        )


        # -----------------------------------------
        # SAVE TO DATABASE
        # -----------------------------------------

        try:

            db.session.add(
                customer
            )

            db.session.commit()


        except Exception as e:

            db.session.rollback()

            print(
                "CUSTOMER REGISTRATION ERROR:",
                e
            )

            flash(
                "Unable to create the account. "
                "Please try again.",
                "error"
            )

            return redirect(
                url_for("customer_register")
            )


        # -----------------------------------------
        # SUCCESS
        # -----------------------------------------

        flash(
            "Customer account created successfully. "
            "Please login.",
            "success"
        )


        return redirect(
            url_for("customer_login")
        )


    # ---------------------------------------------
    # SHOW REGISTRATION PAGE
    # ---------------------------------------------

    return render_template(
        "customer_register.html"
    )
# =========================================================
# CUSTOMER TRANSACTIONS
# =========================================================

@app.route("/customer-transactions")
def customer_transactions():

    return render_template(
        "customer_transactions.html"
    )


# =========================================================
# EXPLORE PRODUCTS
# =========================================================

@app.route("/explore-products")
def explore_products():

    products = Product.query.filter_by(
        status="Active"
    ).order_by(
        Product.created_at.desc()
    ).all()

    return render_template(
        "explore_products.html",
        products=products
    )
# =========================================================
# CUSTOMER PROFILE
# =========================================================

@app.route("/customer-profile")
def customer_profile():

    return render_template(
        "customer_profile.html"
    )


# =========================================================
# ADMIN PRODUCTS
# =========================================================

@app.route("/products")
def products():

    products = Product.query.order_by(
        Product.created_at.desc()
    ).all()

    return render_template(
        "products.html",
        products=products
    )


# =========================================================
# ADD PRODUCT
# =========================================================
@app.route("/products/add", methods=["POST"])
def add_product():

    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    details = request.form.get("details", "").strip()
    price = request.form.get("price", "").strip()
    image_url = request.form.get("image_url", "").strip()
    status = request.form.get("status", "Active")

    # Validate required fields
    if not name or not price:
        flash("Product name and price are required.", "error")
        return redirect(url_for("products"))

    # Validate price
    try:
        price = float(price)
    except ValueError:
        flash("Please enter a valid price.", "error")
        return redirect(url_for("products"))

    # Create product
    product = Product(
        name=name,
        category=category,
        details=details,
        image_url=image_url,
        price=price,
        status=status
    )

    db.session.add(product)
    db.session.commit()

    flash("Product added successfully.", "success")

    return redirect(url_for("products"))

@app.route("/orders/add", methods=["POST"])
def add_order():

    product_id = request.form.get("product_id")
    quantity = request.form.get("quantity", "1")

    # Validate product ID
    if not product_id:
        return redirect(
            url_for("explore_products")
        )

    # Validate quantity
    try:
        quantity = int(quantity)

        if quantity < 1:
            quantity = 1

    except (ValueError, TypeError):
        quantity = 1


    # Find product
    product = Product.query.get(product_id)

    if not product:
        flash(
            "Product not found.",
            "error"
        )

        return redirect(
            url_for("explore_products")
        )


    # Create order
    order = Order(

        product_id=product.id,

        product_name=product.name,

        price=product.price,

        quantity=quantity,

        status="Pending"
    )


    db.session.add(order)

    db.session.commit()


    flash(
        "Order placed successfully!",
        "success"
    )


    return redirect(
        url_for("explore_products")
    )


@app.route("/orders")
def orders():

    orders = Order.query.order_by(
        Order.created_at.desc()
    ).all()

    return render_template(
        "orders.html",
        orders=orders
    )

@app.route("/ai-prediction", methods=["GET", "POST"])
def ai_prediction():

    prediction = None

    form_data = {
        "income": "",
        "expenses": "",
        "receivables": "",
        "payables": "",
        "cash_balance": ""
    }

    if request.method == "POST":

        try:

            # Get values from form
            form_data["income"] = request.form.get("income", "")
            form_data["expenses"] = request.form.get("expenses", "")
            form_data["receivables"] = request.form.get("receivables", "")
            form_data["payables"] = request.form.get("payables", "")
            form_data["cash_balance"] = request.form.get("cash_balance", "")

            # Convert to numbers
            income = float(form_data["income"])
            expenses = float(form_data["expenses"])
            receivables = float(form_data["receivables"])
            payables = float(form_data["payables"])
            cash_balance = float(form_data["cash_balance"])

            # ==========================================
            # CALL TRAINED ML MODEL
            # ==========================================

            prediction = predict_risk(
                income=income,
                expenses=expenses,
                receivables=receivables,
                payables=payables,
                cash_balance=cash_balance
            )

        except (ValueError, TypeError):

            flash(
                "Please enter valid financial values.",
                "error"
            )

    return render_template(
        "ai_prediction.html",
        prediction=prediction,
        form_data=form_data
    )


# =========================================================
# STAFF & PAYROLL
# =========================================================

@app.route("/staff")
def staff():

    staff_members = Staff.query.order_by(
        Staff.created_at.desc()
    ).all()

    total_payroll = sum(
        float(member.monthly_salary or 0)
        for member in staff_members
        if member.status == "Active"
    )

    active_staff = sum(
        1
        for member in staff_members
        if member.status == "Active"
    )

    inactive_staff = sum(
        1
        for member in staff_members
        if member.status == "Inactive"
    )

    return render_template(
        "staff.html",
        staff_members=staff_members,
        total_payroll=total_payroll,
        active_staff=active_staff,
        inactive_staff=inactive_staff
    )


@app.route("/staff/add", methods=["POST"])
def add_staff():

    name = request.form.get("name")
    role = request.form.get("role")
    salary = request.form.get("monthly_salary")
    salary_day = request.form.get("salary_day")
    status = request.form.get(
        "status",
        "Active"
    )

    if not name or not salary:

        flash(
            "Staff name and salary are required.",
            "error"
        )

        return redirect("/staff")

    try:

        monthly_salary = float(salary)

        salary_day = int(
            salary_day or 1
        )

        if monthly_salary < 0:
            raise ValueError

        if salary_day < 1 or salary_day > 31:
            raise ValueError

    except (ValueError, TypeError):

        flash(
            "Please enter valid salary and salary date.",
            "error"
        )

        return redirect("/staff")

    new_staff = Staff(

        name=name,

        role=role,

        monthly_salary=monthly_salary,

        salary_day=salary_day,

        status=status

    )

    db.session.add(new_staff)

    db.session.commit()

    flash(
        "Staff member added successfully.",
        "success"
    )

    return redirect("/staff")

@app.route("/forecast")
def forecast():
    return render_template("forecast.html")


def calculate_expense_engine():

    # =====================================================
    # CURRENT MONTH
    # =====================================================

    today = date.today()


    # =====================================================
    # STAFF & PAYROLL
    # =====================================================

    staff_payroll = db.session.query(
        func.coalesce(
            func.sum(Staff.monthly_salary),
            0
        )
    ).filter(
        Staff.status == "Active"
    ).scalar()

    staff_payroll = float(
        staff_payroll or 0
    )


    # =====================================================
    # EXPENSE SETTINGS
    # =====================================================

    settings = ExpenseSettings.query.first()


    # Create default settings if missing

    if not settings:

        settings = ExpenseSettings(

            purchasing_inventory=20000,

            buying_raw_materials=15000,

            supplier_payments=10000,

            electricity=5000,

            internet=1500,

            rent=15000,

            water=1000,

            maintenance=2000

        )

        db.session.add(settings)

        db.session.commit()


    # =====================================================
    # SUPPLIER & INVENTORY
    # =====================================================

    purchasing_inventory = float(
        settings.purchasing_inventory or 0
    )

    buying_raw_materials = float(
        settings.buying_raw_materials or 0
    )

    supplier_payments = float(
        settings.supplier_payments or 0
    )


    supplier_inventory = (
        purchasing_inventory
        + buying_raw_materials
        + supplier_payments
    )


    # =====================================================
    # OFFICE & UTILITIES
    # =====================================================

    electricity = float(
        settings.electricity or 0
    )

    internet = float(
        settings.internet or 0
    )

    rent = float(
        settings.rent or 0
    )

    water = float(
        settings.water or 0
    )

    maintenance = float(
        settings.maintenance or 0
    )


    office_utilities = (
        electricity
        + internet
        + rent
        + water
        + maintenance
    )


    # =====================================================
    # OTHER EXPENSES
    # =====================================================

    other_expenses = db.session.query(
        func.coalesce(
            func.sum(Expense.amount),
            0
        )
    ).filter(
        Expense.category == "Other Expenses",
        Expense.expense_date >= today.replace(day=1),
        Expense.expense_date <= today
    ).scalar()

    other_expenses = float(
        other_expenses or 0
    )


    # =====================================================
    # TOTAL EXPENSES
    # =====================================================

    total_expenses = (
        staff_payroll
        + supplier_inventory
        + office_utilities
        + other_expenses
    )


    # =====================================================
    # PERCENTAGES
    # =====================================================

    def percentage(value):

        if total_expenses == 0:
            return 0

        return round(
            (value / total_expenses) * 100,
            1
        )


    # =====================================================
    # RETURN
    # =====================================================

    return {

        "staff_payroll":
            staff_payroll,

        "purchasing_inventory":
            purchasing_inventory,

        "buying_raw_materials":
            buying_raw_materials,

        "supplier_payments":
            supplier_payments,

        "supplier_inventory":
            supplier_inventory,

        "electricity":
            electricity,

        "internet":
            internet,

        "rent":
            rent,

        "water":
            water,

        "maintenance":
            maintenance,

        "office_utilities":
            office_utilities,

        "other_expenses":
            other_expenses,

        "total_expenses":
            total_expenses,

        "staff_percentage":
            percentage(staff_payroll),

        "supplier_percentage":
            percentage(supplier_inventory),

        "office_percentage":
            percentage(office_utilities),

        "other_percentage":
            percentage(other_expenses)
    }

@app.route("/expenses/add", methods=["POST"])
def add_expense():

    print("\n========== ADD EXPENSE REQUEST ==========")

    description = request.form.get("description", "").strip()
    amount = request.form.get("amount", "").strip()
    expense_date = request.form.get("expense_date", "").strip()
    expense_type = request.form.get("expense_type", "One-time").strip()

    # This form is ONLY for Other Expenses
    category = "Other Expenses"

    print("Description:", description)
    print("Amount:", amount)
    print("Date:", expense_date)
    print("Type:", expense_type)
    print("Category:", category)

    # -----------------------------
    # VALIDATION
    # -----------------------------

    if not description:
        flash("Please enter an expense name.", "error")
        return redirect(url_for("expenses"))

    if not amount:
        flash("Please enter an expense amount.", "error")
        return redirect(url_for("expenses"))

    try:
        amount = float(amount)

        if amount <= 0:
            raise ValueError

    except (ValueError, TypeError):
        flash("Please enter a valid amount.", "error")
        return redirect(url_for("expenses"))

    # -----------------------------
    # DATE
    # -----------------------------

    try:

        if expense_date:
            expense_date = datetime.strptime(
                expense_date,
                "%Y-%m-%d"
            ).date()

        else:
            expense_date = date.today()

    except ValueError:

        flash("Invalid expense date.", "error")
        return redirect(url_for("expenses"))

    # -----------------------------
    # CREATE DATABASE RECORD
    # -----------------------------

    try:

        new_expense = Expense(
            category="Other Expenses",
            expense_type=expense_type,
            amount=amount,
            description=description,
            expense_date=expense_date
        )

        db.session.add(new_expense)

        db.session.commit()

        print("SUCCESS: Expense saved to database")
        print("====================================\n")

        flash(
            "Other expense added successfully!",
            "success"
        )

        return redirect(url_for("expenses"))

    except Exception as e:

        db.session.rollback()

        print("ERROR WHILE SAVING EXPENSE:")
        print(e)
        print("====================================\n")

        flash(
            "Could not save the expense. Check the Flask terminal.",
            "error"
        )

        return redirect(url_for("expenses"))

@app.route("/expenses")
def expenses():

    today = date.today()
    month_start = today.replace(day=1)

    # ==========================================
    # STAFF PAYROLL
    # ==========================================

    staff_payroll = db.session.query(
        func.coalesce(
            func.sum(Staff.monthly_salary),
            0
        )
    ).filter(
        Staff.status == "Active"
    ).scalar()

    staff_payroll = float(staff_payroll or 0)


    # ==========================================
    # SUPPLIER & INVENTORY
    # ==========================================

    supplier_inventory = db.session.query(
        func.coalesce(
            func.sum(Expense.amount),
            0
        )
    ).filter(
        Expense.category == "Supplier & Inventory",
        Expense.expense_date >= month_start,
        Expense.expense_date <= today
    ).scalar()

    supplier_inventory = float(
        supplier_inventory or 0
    )


    # ==========================================
    # OFFICE & UTILITIES
    # ==========================================

    office_utilities = db.session.query(
        func.coalesce(
            func.sum(Expense.amount),
            0
        )
    ).filter(
        Expense.category == "Office & Utilities",
        Expense.expense_date >= month_start,
        Expense.expense_date <= today
    ).scalar()

    office_utilities = float(
        office_utilities or 0
    )


    # ==========================================
    # OTHER EXPENSES
    # ==========================================

    other_expenses = db.session.query(
        func.coalesce(
            func.sum(Expense.amount),
            0
        )
    ).filter(
        Expense.category == "Other Expenses",
        Expense.expense_date >= month_start,
        Expense.expense_date <= today
    ).scalar()

    other_expenses = float(
        other_expenses or 0
    )


    # ==========================================
    # TOTAL
    # ==========================================

    total_expenses = (
        staff_payroll
        + supplier_inventory
        + office_utilities
        + other_expenses
    )


    # ==========================================
    # PERCENTAGES
    # ==========================================

    def percentage(value):

        if total_expenses == 0:
            return 0

        return round(
            (value / total_expenses) * 100,
            1
        )


    engine = {
        "staff_payroll": staff_payroll,

        "supplier_inventory":
            supplier_inventory,

        "office_utilities":
            office_utilities,

        "other_expenses":
            other_expenses,

        "total_expenses":
            total_expenses,

        "staff_percentage":
            percentage(staff_payroll),

        "supplier_percentage":
            percentage(supplier_inventory),

        "office_percentage":
            percentage(office_utilities),

        "other_percentage":
            percentage(other_expenses)
    }


    # ==========================================
    # EXPENSE RECORDS
    # ==========================================

    expense_records = Expense.query.order_by(
        Expense.expense_date.desc(),
        Expense.id.desc()
    ).all()


    # ==========================================
    # MONTHLY SPENDING
    # ==========================================

    monthly_rows = db.session.query(
        extract(
            "month",
            Expense.expense_date
        ).label("month"),

        func.sum(
            Expense.amount
        ).label("total")

    ).filter(

        Expense.expense_date >=
        month_start.replace(month=1)

    ).group_by(

        extract(
            "month",
            Expense.expense_date
        )

    ).order_by(

        extract(
            "month",
            Expense.expense_date
        )

    ).all()


    monthly_spending = []

    for row in monthly_rows:

        monthly_spending.append({
            "month": int(row.month),
            "total": float(row.total or 0)
        })


    return render_template(
        "expenses.html",

        expense_records=expense_records,

        engine=engine,

        monthly_spending=monthly_spending
    )

# =========================================================
# RECEIVABLE TOTAL
# =========================================================

def get_total_receivables():

    total = db.session.query(
        func.coalesce(
            func.sum(Receivable.amount),
            0
        )
    ).filter(
        Receivable.status != "Paid"
    ).scalar()

    return float(total or 0)


# =========================================================
# PAYABLE TOTAL
# =========================================================

def get_total_payables():

    total = db.session.query(
        func.coalesce(
            func.sum(Payable.amount),
            0
        )
    ).filter(
        Payable.status != "Paid"
    ).scalar()

    return float(total or 0)

# =========================================================
# RECEIVABLES DUE SOON
# =========================================================

def get_receivables_due_soon(days=30):

    today = date.today()

    future_date = (
        today +
        timedelta(days=days)
    )

    total = db.session.query(
        func.coalesce(
            func.sum(Receivable.amount),
            0
        )
    ).filter(

        Receivable.status != "Paid",

        Receivable.due_date >= today,

        Receivable.due_date <= future_date

    ).scalar()

    return float(total or 0)


# =========================================================
# PAYABLES DUE SOON
# =========================================================

def get_payables_due_soon(days=30):

    today = date.today()

    future_date = (
        today +
        timedelta(days=days)
    )

    total = db.session.query(
        func.coalesce(
            func.sum(Payable.amount),
            0
        )
    ).filter(

        Payable.status != "Paid",

        Payable.due_date >= today,

        Payable.due_date <= future_date

    ).scalar()

    return float(total or 0)

# =========================================================
# RECEIVABLES & PAYABLES
# =========================================================

@app.route("/receivables-payables")
def receivables_payables():

    receivables = Receivable.query.order_by(
        Receivable.due_date.asc(),
        Receivable.id.desc()
    ).all()

    payables = Payable.query.order_by(
        Payable.due_date.asc(),
        Payable.id.desc()
    ).all()

    total_receivables = sum(
        float(r.amount or 0)
        for r in receivables
        if r.status != "Paid"
    )

    total_payables = sum(
        float(p.amount or 0)
        for p in payables
        if p.status != "Paid"
    )

    today = date.today()

    due_soon_receivables = sum(
        float(r.amount or 0)
        for r in receivables
        if (
            r.status != "Paid"
            and r.due_date
            and today <= r.due_date <= today + timedelta(days=30)
        )
    )

    due_soon_payables = sum(
        float(p.amount or 0)
        for p in payables
        if (
            p.status != "Paid"
            and p.due_date
            and today <= p.due_date <= today + timedelta(days=30)
        )
    )

    return render_template(
        "receivables_payables.html",
        receivables=receivables,
        payables=payables,
        total_receivables=total_receivables,
        total_payables=total_payables,
        due_soon_receivables=due_soon_receivables,
        due_soon_payables=due_soon_payables
    )


# =========================================================
# ADD RECEIVABLE
# =========================================================

@app.route("/receivables/add", methods=["POST"])
def add_receivable():

    customer_name = request.form.get(
        "customer_name",
        ""
    ).strip()

    invoice_number = request.form.get(
        "invoice_number",
        ""
    ).strip()

    amount = request.form.get(
        "amount",
        ""
    ).strip()

    due_date = request.form.get(
        "due_date",
        ""
    ).strip()

    status = request.form.get(
        "status",
        "Pending"
    ).strip()


    if not customer_name or not amount or not due_date:

        flash(
            "Customer, amount and due date are required.",
            "error"
        )

        return redirect(
            url_for("receivables_payables")
        )


    try:

        amount = float(amount)

        if amount < 0:
            raise ValueError

        due_date = datetime.strptime(
            due_date,
            "%Y-%m-%d"
        ).date()

    except (ValueError, TypeError):

        flash(
            "Please enter valid receivable details.",
            "error"
        )

        return redirect(
            url_for("receivables_payables")
        )


    receivable = Receivable(

        customer_name=customer_name,

        invoice_number=invoice_number,

        amount=amount,

        due_date=due_date,

        status=status

    )


    db.session.add(receivable)
    db.session.commit()


    flash(
        "Receivable added successfully.",
        "success"
    )


    return redirect(
        url_for("receivables_payables")
    )


# =========================================================
# ADD PAYABLE
# =========================================================

@app.route("/payables/add", methods=["POST"])
def add_payable():

    supplier_name = request.form.get(
        "supplier_name",
        ""
    ).strip()

    bill_number = request.form.get(
        "bill_number",
        ""
    ).strip()

    amount = request.form.get(
        "amount",
        ""
    ).strip()

    due_date = request.form.get(
        "due_date",
        ""
    ).strip()

    status = request.form.get(
        "status",
        "Pending"
    ).strip()


    if not supplier_name or not amount or not due_date:

        flash(
            "Supplier, amount and due date are required.",
            "error"
        )

        return redirect(
            url_for("receivables_payables")
        )


    try:

        amount = float(amount)

        if amount < 0:
            raise ValueError

        due_date = datetime.strptime(
            due_date,
            "%Y-%m-%d"
        ).date()

    except (ValueError, TypeError):

        flash(
            "Please enter valid payable details.",
            "error"
        )

        return redirect(
            url_for("receivables_payables")
        )


    payable = Payable(

        supplier_name=supplier_name,

        bill_number=bill_number,

        amount=amount,

        due_date=due_date,

        status=status

    )


    db.session.add(payable)
    db.session.commit()


    flash(
        "Payable added successfully.",
        "success"
    )


    return redirect(
        url_for("receivables_payables")
    )


# =========================================================
# UPDATE RECEIVABLE
# =========================================================

@app.route("/receivables/<int:receivable_id>/update", methods=["POST"])
def update_receivable(receivable_id):

    receivable = Receivable.query.get_or_404(
        receivable_id
    )

    amount = request.form.get(
        "amount",
        ""
    ).strip()

    status = request.form.get(
        "status",
        "Pending"
    ).strip()

    due_date = request.form.get(
        "due_date",
        ""
    ).strip()


    try:

        amount = float(amount)

        if amount < 0:
            raise ValueError

        receivable.amount = amount

        receivable.status = status

        if due_date:

            receivable.due_date = datetime.strptime(
                due_date,
                "%Y-%m-%d"
            ).date()

        db.session.commit()

        flash(
            "Receivable updated successfully.",
            "success"
        )

    except (ValueError, TypeError):

        db.session.rollback()

        flash(
            "Invalid receivable values.",
            "error"
        )


    return redirect(
        url_for("receivables_payables")
    )


# =========================================================
# UPDATE PAYABLE
# =========================================================

@app.route("/payables/<int:payable_id>/update", methods=["POST"])
def update_payable(payable_id):

    payable = Payable.query.get_or_404(
        payable_id
    )

    amount = request.form.get(
        "amount",
        ""
    ).strip()

    status = request.form.get(
        "status",
        "Pending"
    ).strip()

    due_date = request.form.get(
        "due_date",
        ""
    ).strip()


    try:

        amount = float(amount)

        if amount < 0:
            raise ValueError

        payable.amount = amount

        payable.status = status

        if due_date:

            payable.due_date = datetime.strptime(
                due_date,
                "%Y-%m-%d"
            ).date()

        db.session.commit()

        flash(
            "Payable updated successfully.",
            "success"
        )

    except (ValueError, TypeError):

        db.session.rollback()

        flash(
            "Invalid payable values.",
            "error"
        )


    return redirect(
        url_for("receivables_payables")
    )


# =========================================================
# DELETE RECEIVABLE
# =========================================================

@app.route("/receivables/<int:receivable_id>/delete", methods=["POST"])
def delete_receivable(receivable_id):

    receivable = Receivable.query.get_or_404(
        receivable_id
    )

    db.session.delete(receivable)
    db.session.commit()

    flash(
        "Receivable deleted.",
        "success"
    )

    return redirect(
        url_for("receivables_payables")
    )


# =========================================================
# DELETE PAYABLE
# =========================================================

@app.route("/payables/<int:payable_id>/delete", methods=["POST"])
def delete_payable(payable_id):

    payable = Payable.query.get_or_404(
        payable_id
    )

    db.session.delete(payable)
    db.session.commit()

    flash(
        "Payable deleted.",
        "success"
    )

    return redirect(
        url_for("receivables_payables")
    )

# =========================================================
# LIVE RECEIVABLE TOTAL
# =========================================================

def get_live_receivables():

    total = db.session.query(
        func.coalesce(
            func.sum(Receivable.amount),
            0
        )
    ).filter(
        Receivable.status != "Paid"
    ).scalar()

    return float(total or 0)


# =========================================================
# LIVE PAYABLE TOTAL
# =========================================================

def get_live_payables():

    total = db.session.query(
        func.coalesce(
            func.sum(Payable.amount),
            0
        )
    ).filter(
        Payable.status != "Paid"
    ).scalar()

    return float(total or 0)


# =========================================================
# RECEIVABLES DUE SOON
# =========================================================

def get_receivables_due_soon(days=30):

    today = date.today()

    future_date = (
        today + timedelta(days=days)
    )

    total = db.session.query(
        func.coalesce(
            func.sum(Receivable.amount),
            0
        )
    ).filter(

        Receivable.status != "Paid",

        Receivable.due_date >= today,

        Receivable.due_date <= future_date

    ).scalar()

    return float(total or 0)


# =========================================================
# PAYABLES DUE SOON
# =========================================================

def get_payables_due_soon(days=30):

    today = date.today()

    future_date = (
        today + timedelta(days=days)
    )

    total = db.session.query(
        func.coalesce(
            func.sum(Payable.amount),
            0
        )
    ).filter(

        Payable.status != "Paid",

        Payable.due_date >= today,

        Payable.due_date <= future_date

    ).scalar()

    return float(total or 0)

with app.app_context():
    db.create_all()


# =========================================================
# ADD CUSTOMER
# =========================================================

@app.route(
    "/customers/add",
    methods=["POST"]
)
def add_customer():

    name = request.form.get(
        "name",
        ""
    ).strip()

    company_name = request.form.get(
        "company_name",
        ""
    ).strip()

    email = request.form.get(
        "email",
        ""
    ).strip().lower()

    phone = request.form.get(
        "phone",
        ""
    ).strip()

    password = request.form.get(
        "password",
        ""
    ).strip()


    # -----------------------------------------
    # VALIDATION
    # -----------------------------------------

    if not name or not email:

        flash(
            "Customer name and email are required.",
            "error"
        )

        return redirect(
            url_for("customers")
        )


    # -----------------------------------------
    # DUPLICATE EMAIL
    # -----------------------------------------

    existing = Customer.query.filter_by(
        email=email
    ).first()


    if existing:

        flash(
            "A customer with this email already exists.",
            "error"
        )

        return redirect(
            url_for("customers")
        )


    # -----------------------------------------
    # DEFAULT CUSTOMER PASSWORD
    # -----------------------------------------

    if not password:

        password = "Customer@123"


    # -----------------------------------------
    # CREATE CUSTOMER
    # -----------------------------------------

    customer = Customer(

        name=name,

        email=email,

        password=generate_password_hash(
            password
        ),

        phone=phone,

        company_name=company_name

    )


    db.session.add(customer)

    db.session.commit()


    flash(
        f"Customer {name} added successfully.",
        "success"
    )


    return redirect(
        url_for("customers")
    )


# =========================================================
# CUSTOMER DETAILS
# =========================================================
# =========================================================
# CUSTOMER DETAILS
# =========================================================

@app.route("/customers/<int:customer_id>")
def customer_details(customer_id):

    customer = Customer.query.get_or_404(
        customer_id
    )

    # Get receivables belonging to this customer
    receivables = (
        Receivable.query
        .filter_by(
            customer_id=customer_id
        )
        .order_by(
            Receivable.due_date.asc()
        )
        .all()
    )

    total_invoiced = sum(
        float(r.amount or 0)
        for r in receivables
    )

    total_outstanding = sum(
        float(r.amount or 0)
        for r in receivables
        if str(r.status).lower() != "paid"
    )

    return render_template(
        "customer_details.html",

        customer=customer,

        receivables=receivables,

        total_invoiced=total_invoiced,

        total_outstanding=total_outstanding,

            now_date=date.today()

    )
# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    app.run(debug=True, use_reloader=False)