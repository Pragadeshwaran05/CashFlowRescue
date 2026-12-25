# 💜 CashFlow Rescue AI

\<h1 align="center">💰 CashFlow Rescue AI\</h1>

\<h3 align="center">Your Intelligent Financial Companion 🚀\</h3>

\<p align="center">   An AI-powered financial management and rescue platform that helps businesses monitor cash flow, predict financial risks, and make smarter financial decisions. \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" />   \<img src="[https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white](https://img.shields.io/badge/Flask-000000?style=for-the-badge\&logo=flask\&logoColor=white)" />   \<img src="[https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge\&logo=postgresql\&logoColor=white)" />   \<img src="[https://img.shields.io/badge/Machine%20Learning-FF6F00?style=for-the-badge&logo=scikitlearn&logoColor=white](https://img.shields.io/badge/Machine%20Learning-FF6F00?style=for-the-badge\&logo=scikitlearn\&logoColor=white)" />   \<img src="[https://img.shields.io/badge/Deployment-Vercel-black?style=for-the-badge&logo=vercel](https://img.shields.io/badge/Deployment-Vercel-black?style=for-the-badge\&logo=vercel)" /> \</p>

\<p align="center">   \<a href="[https://cashflowrescue.vercel.app/](https://cashflowrescue.vercel.app/)">🌐 Live Demo\</a> •   \<a href="[https://github.com/Pragadeshwaran05/CashFlowRescue](https://github.com/Pragadeshwaran05/CashFlowRescue)">📂 GitHub Repository\</a> \</p>

---

## 🌟 About The Project

**CashFlow Rescue AI** is an intelligent financial management platform designed to help businesses understand, monitor, and improve their financial health.

Managing cash flow is one of the biggest challenges for small and medium-sized businesses. Unexpected expenses, delayed customer payments, poor financial planning, and cash shortages can affect business operations.

CashFlow Rescue AI addresses these challenges by combining financial tracking, predictive analytics, and AI-powered recommendations in one platform.

### 🎯 Our Mission

To transform traditional financial management into a smarter, data-driven process that helps businesses identify financial risks early and take preventive action.

---

## ✨ Key Features

| Feature                   | Description                                                    |
| ------------------------- | -------------------------------------------------------------- |
| 💰 Cash Flow Management   | Monitor business income, expenses, and available cash.         |
| 🤖 AI Financial Insights  | Generate intelligent financial recommendations.                |
| 📊 Cash Flow Forecasting  | Analyze financial patterns and predict future cash flow.       |
| ⚠️ Risk Detection         | Identify potential financial risks and cash shortages.         |
| 🔮 What-If Analysis       | Explore different financial scenarios before making decisions. |
| 👥 Customer Management    | Manage customer information and financial transactions.        |
| 💳 Receivables & Payables | Track pending customer payments and business obligations.      |
| 📦 Product Management     | Manage business products and orders.                           |
| 👨‍💼 Staff Management    | Maintain employee and staff information.                       |
| 📈 Expense Tracking       | Record and monitor business expenses.                          |

---

## 🧠 What Makes It Special?

- **Predictive Intelligence:** Uses machine learning to analyze financial patterns.
- **Proactive Risk Management:** Helps identify potential cash shortages before they become serious problems.
- **Smart Decision Support:** Provides useful insights for better financial planning.
- **Centralized Management:** Brings essential business financial operations into one platform.
- **Scenario Simulation:** Helps businesses understand the possible impact of financial decisions.

---

## 🛠️ Technology Stack

### Frontend

- HTML5
- CSS3
- JavaScript
- Bootstrap (where used)

### Backend

- Python
- Flask
- Flask-SQLAlchemy

### Database

- PostgreSQL
- Neon Database
- SQLAlchemy ORM

### Artificial Intelligence & Machine Learning

- Scikit-learn
- Pandas
- NumPy
- SciPy
- Joblib

### Deployment & Tools

- Git & GitHub
- Vercel
- Visual Studio Code

---

## 🏗️ Project Architecture

```text
              CASHFLOW RESCUE AI
                      |
          +-----------+-----------+
          |                       |
      Frontend                Backend
   HTML / CSS / JS              Flask
          |                       |
          |               Business Logic
          |                       |
          |          +------------+------------+
          |          |            |            |
          |      Financial      Machine      Customer
          |      Management     Learning     Management
          |          |            |            |
          |          +------------+------------+
          |                       |
          |                   Database
          |                  PostgreSQL
          |                       |
          +-----------------------+
                      |
               AI-Powered Insights
                      |
             Financial Decisions
```

---

## 📁 Project Structure

```text
CashFlowRescue/
│
├── app.py
├── models.py
├── requirements.txt
├── vercel.json
├── README.md
├── .gitignore
│
├── ml/
│   ├── feature_engineering.py
│   ├── predict_forecast.py
│   ├── predict_risk.py
│   ├── recommendation_engine.py
│   ├── train_forecast.py
│   └── train_risk.py
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
└── templates/
    ├── home.html
    ├── role_selection.html
    ├── customer_dashboard.html
    ├── customer_login.html
    ├── customer_register.html
    ├── cashflow.html
    ├── forecast.html
    ├── risk_alerts.html
    ├── expenses.html
    ├── customers.html
    ├── products.html
    ├── orders.html
    ├── staff.html
    └── what_if.html
```

---

## ⚙️ Installation & Setup

Follow these steps to run CashFlow Rescue AI locally.

### 1. Clone the Repository

```bash
git clone https://github.com/Pragadeshwaran05/CashFlowRescue.git
```

### 2. Navigate to the Project Directory

```bash
cd CashFlowRescue
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate Virtual Environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create a `.env` file in the project root directory.

```env
DATABASE_URL=your_neon_postgresql_connection_string
```

Use your own Neon PostgreSQL connection string.

**Important:** Never upload your `.env` file or database credentials to GitHub.

### 7. Run the Application

```bash
python app.py
```

### 8. Open in Browser

```text
http://127.0.0.1:5000
```

---

## ☁️ Deployment

CashFlow Rescue AI is configured for deployment using **Vercel** with a PostgreSQL database hosted on **Neon**.

Deployment requirements:

1. Push the project to GitHub.
2. Import the repository into Vercel.
3. Configure the `DATABASE_URL` environment variable in Vercel.
4. Configure the Python dependencies.
5. Deploy the application.

---

## 🔐 Security

- Database credentials are stored using environment variables.
- Sensitive configuration files are excluded through `.gitignore`.
- Database access is managed through SQLAlchemy.
- Never expose private API keys, passwords, or database credentials in public repositories.

---

## 🚀 Future Enhancements

- Advanced AI-based financial rescue recommendations.
- Real-time financial notifications.
- Interactive financial analytics dashboard.
- Advanced business performance analysis.
- Automated financial report generation.
- Enhanced predictive models for cash flow management.

---

## 🎯 Project Goals

CashFlow Rescue AI aims to make financial intelligence more accessible to businesses by combining financial management with predictive analytics.

**Track smarter. Predict earlier. Rescue financially.**

---

## 👨‍💻 Developer

**Pragadeshwaran Esh**

GitHub: [@Pragadeshwaran05](https://github.com/Pragadeshwaran05)

Project: [CashFlow Rescue AI](https://github.com/Pragadeshwaran05/CashFlowRescue)

---

\<p align="center">
&#x20; 💜 \<b>Built with Python, AI & Innovation\</b>
&#x20; \<br/>
&#x20; ⭐ If you find this project interesting, consider giving it a star!
\</p>
