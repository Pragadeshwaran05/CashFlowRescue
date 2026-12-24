from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from datetime import datetime, date

from sqlalchemy import func, extract



db = SQLAlchemy()

def calculate_expense_engine():

    today = date.today()

    month_start = today.replace(day=1)

    # =====================================================
    # 1. STAFF & PAYROLL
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
    # 2. SUPPLIER & INVENTORY
    # =====================================================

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


    # =====================================================
    # 3. OFFICE & UTILITIES
    # =====================================================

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


    # =====================================================
    # 4. OTHER EXPENSES
    # =====================================================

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


    # =====================================================
    # TOTAL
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

        if total_expenses <= 0:
            return 0

        return round(
            (value / total_expenses) * 100,
            1
        )


    return {

        "staff_payroll":
            staff_payroll,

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
# =========================================================
# USER
# =========================================================

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(120), nullable=False)

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(30),
        nullable=False,
        default="customer"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# =========================================================
# CUSTOMER
# =========================================================
# =========================================================
# CUSTOMER
# =========================================================

class Customer(db.Model):

    __tablename__ = "customers"


    id = db.Column(
        db.Integer,
        primary_key=True
    )


    name = db.Column(
        db.String(120),
        nullable=False
    )


    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )


    password = db.Column(
        db.String(255),
        nullable=False
    )


    phone = db.Column(
        db.String(30)
    )


    company_name = db.Column(
        db.String(150)
    )


    # Customer-specific opening balance
    opening_balance = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=0
    )


    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


    # Relationships
    transactions = db.relationship(
        "Transaction",
        backref="customer",
        lazy=True
    )


    expenses = db.relationship(
        "Expense",
        backref="customer",
        lazy=True
    )


    staff_members = db.relationship(
        "Staff",
        backref="customer",
        lazy=True
    )


    receivables = db.relationship(
        "Receivable",
        backref="customer",
        lazy=True
    )


    payables = db.relationship(
        "Payable",
        backref="customer",
        lazy=True
    )


    orders = db.relationship(
        "Order",
        backref="customer",
        lazy=True
    )

# =========================================================
# TRANSACTION
# =========================================================
# =========================================================
# TRANSACTION
# =========================================================

class Transaction(db.Model):

    __tablename__ = "transactions"


    id = db.Column(
        db.Integer,
        primary_key=True
    )


    # -----------------------------------------
    # CUSTOMER OWNER
    # -----------------------------------------

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=True,
        index=True
    )


    description = db.Column(
        db.String(200),
        nullable=False
    )


    category = db.Column(
        db.String(100)
    )


    # Python attribute = type
    # Database column = transaction_type

    type = db.Column(
        "transaction_type",
        db.String(20),
        nullable=False
    )


    account = db.Column(
        db.String(150)
    )


    amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )


    transaction_date = db.Column(
        db.Date,
        nullable=False
    )


    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )
# =========================================================
# EXPENSE
# =========================================================
# =========================================================
# EXPENSE
# =========================================================

class Expense(db.Model):

    __tablename__ = "expenses"


    id = db.Column(
        db.Integer,
        primary_key=True
    )


    # -----------------------------------------
    # CUSTOMER OWNER
    # -----------------------------------------

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=True,
        index=True
    )


    # Main category
    # Supplier & Inventory
    # Office & Utilities
    # Other Expenses

    category = db.Column(
        db.String(100),
        nullable=False
    )


    # Sub-category / expense type

    expense_type = db.Column(
        db.String(150),
        nullable=False
    )


    amount = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )


    description = db.Column(
        db.Text
    )


    expense_date = db.Column(
        db.Date,
        nullable=False,
        default=date.today
    )


    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

class ExpenseSettings(db.Model):

    __tablename__ = "expense_settings"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    purchasing_inventory = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=20000
    )

    buying_raw_materials = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=15000
    )

    supplier_payments = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=10000
    )

    electricity = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=5000
    )

    internet = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=1500
    )

    rent = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=15000
    )

    water = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=1000
    )

    maintenance = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=2000
    )

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Product name
    name = db.Column(
        db.String(150),
        nullable=False
    )

    # Product category
    category = db.Column(
        db.String(100)
    )

    # Product details / description
    details = db.Column(
        db.Text
    )

    # Product photo URL/path
    image_url = db.Column(
        db.Text
    )

    # Product price
    price = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    # Active / Inactive
    status = db.Column(
        db.String(30),
        default="Active"
    )

    # Created date
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    customer_id = db.Column(
    db.Integer,
    db.ForeignKey("customers.id"),
    nullable=True,
    index=True
)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id"),
        nullable=False
    )

    product_name = db.Column(
        db.String(150),
        nullable=False
    )

    price = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )

    status = db.Column(
        db.String(30),
        default="Pending"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

# =========================================================
# STAFF
# =========================================================

class Staff(db.Model):

    __tablename__ = "staff"


    id = db.Column(
        db.Integer,
        primary_key=True
    )


    # -----------------------------------------
    # CUSTOMER OWNER
    # -----------------------------------------

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=True,
        index=True
    )


    name = db.Column(
        db.String(120),
        nullable=False
    )


    role = db.Column(
        db.String(100)
    )


    monthly_salary = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )


    salary_day = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )


    status = db.Column(
        db.String(30),
        nullable=False,
        default="Active"
    )


    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# =========================================================
# RECEIVABLE
# =========================================================
# =========================================================
# RECEIVABLE
# =========================================================
# =========================================================
# RECEIVABLE
# =========================================================
# =========================================================
# RECEIVABLE
# =========================================================

class Receivable(db.Model):

    __tablename__ = "receivables"


    id = db.Column(
        db.Integer,
        primary_key=True
    )


    # -----------------------------------------
    # CUSTOMER OWNER
    # -----------------------------------------

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=True,
        index=True
    )


    # -----------------------------------------
    # CUSTOMER / CLIENT NAME
    # -----------------------------------------

    customer_name = db.Column(
        db.String(150),
        nullable=False
    )


    # -----------------------------------------
    # INVOICE NUMBER
    # -----------------------------------------

    invoice_number = db.Column(
        db.String(100),
        nullable=True
    )


    # -----------------------------------------
    # AMOUNT
    # -----------------------------------------

    amount = db.Column(
        db.Numeric(15, 2),
        nullable=False
    )


    # -----------------------------------------
    # DUE DATE
    # -----------------------------------------

    due_date = db.Column(
        db.Date,
        nullable=False
    )


    # -----------------------------------------
    # STATUS
    # -----------------------------------------

    status = db.Column(
        db.String(30),
        nullable=False,
        default="Pending"
    )


    # -----------------------------------------
    # CREATED DATE
    # -----------------------------------------

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )
# =========================================================
# PAYABLE# =========================================================
# RECEIVABLE
# =========================================================

# =========================================================

# =========================================================
# PAYABLE
# =========================================================

class Payable(db.Model):

    __tablename__ = "payables"


    id = db.Column(
        db.Integer,
        primary_key=True
    )


    # -----------------------------------------
    # CUSTOMER OWNER
    # -----------------------------------------

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=True,
        index=True
    )


    supplier_name = db.Column(
        db.String(150),
        nullable=False
    )


    bill_number = db.Column(
        db.String(100),
        nullable=True
    )


    amount = db.Column(
        db.Numeric(15, 2),
        nullable=False
    )


    due_date = db.Column(
        db.Date,
        nullable=False
    )


    status = db.Column(
        db.String(30),
        nullable=False,
        default="Pending"
    )


    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )



# =========================================================
# CASH FLOW SETTINGS
# =========================================================

class CashFlowSettings(db.Model):

    __tablename__ = "cashflow_settings"


    id = db.Column(
        db.Integer,
        primary_key=True
    )


    # -----------------------------------------
    # CUSTOMER OWNER
    # -----------------------------------------

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=True,
        unique=True,
        index=True
    )


    # -----------------------------------------
    # OPENING BALANCE
    # -----------------------------------------

    opening_balance = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=0
    )


    # -----------------------------------------
    # MANUAL INFLOWS
    # -----------------------------------------

    manual_inflows = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=0
    )


    # -----------------------------------------
    # MANUAL OUTFLOWS
    # -----------------------------------------

    manual_outflows = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=0
    )


    # -----------------------------------------
    # UPDATED TIME
    # -----------------------------------------

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,

        onupdate=datetime.utcnow
    )