# 💜 CashFlow Rescue AI

### 🚀 Your Intelligent Financial Companion

An AI-powered financial management and rescue platform that helps businesses monitor cash flow, identify financial risks, predict potential cash shortages, and make smarter financial decisions.

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white" />
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" />
  <img src="https://img.shields.io/badge/Machine_Learning-FF6F00?style=for-the-badge&logo=scikitlearn&logoColor=white" />
  <img src="https://img.shields.io/badge/Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white" />
</p>

<p align="center">
  🌐 **Live Demo:** https://cashflowrescue.vercel.app/
  <br/>
  📂 **Repository:** https://github.com/Pragadeshwaran05/CashFlowRescue
</p>

---

## 💜 About The Project

**CashFlow Rescue AI** is an intelligent financial management platform designed to help businesses understand, monitor, and improve their financial health.

Unexpected expenses, delayed customer payments, poor financial planning, and cash shortages can affect business operations.

This platform combines financial tracking, predictive analytics, and machine learning to help businesses identify potential financial risks and make informed decisions.

### 🎯 Our Mission

To transform traditional financial management into a smarter, data-driven process that helps businesses identify financial risks early and take preventive action.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 💰 Cash Flow Management | Monitor business income, expenses, and available cash. |
| 🤖 AI Financial Insights | Generate intelligent financial recommendations. |
| 📊 Cash Flow Forecasting | Predict future cash flow using financial patterns. |
| ⚠️ Risk Detection | Identify potential financial risks and cash shortages. |
| 🔮 What-If Analysis | Explore different financial scenarios. |
| 👥 Customer Management | Manage customer information and transactions. |
| 💳 Receivables & Payables | Track pending payments and business obligations. |
| 📦 Product Management | Manage business products and orders. |
| 👨‍💼 Staff Management | Maintain employee information. |
| 📈 Expense Tracking | Record and monitor business expenses. |

---

## 🧠 What Makes It Special?

- **Predictive Intelligence:** Uses machine learning to analyze financial patterns.
- **Proactive Risk Management:** Helps identify potential cash shortages.
- **Smart Decision Support:** Provides insights for better financial planning.
- **Centralized Management:** Combines important business operations in one platform.
- **Scenario Simulation:** Helps evaluate possible financial decisions.

---

## 🛠️ Technology Stack

### 🎨 Frontend
- HTML5
- CSS3
- JavaScript

### ⚙️ Backend
- Python
- Flask
- Flask-SQLAlchemy

### 🗄️ Database
- PostgreSQL
- Neon Database
- SQLAlchemy ORM

### 🤖 AI & Machine Learning
- Scikit-learn
- Pandas
- NumPy
- SciPy
- Joblib

### ☁️ Deployment & Development
- Git & GitHub
- Vercel
- Visual Studio Code

---

## 🏗️ Project Architecture

```text
                 💜 CASHFLOW RESCUE AI
                          |
             +------------+------------+
             |                         |
         Frontend                   Backend
      HTML / CSS / JS                Flask
             |                         |
             |                  Business Logic
             |                         |
             |           +-------------+-------------+
             |           |             |             |
             |       Financial     Machine       Customer
             |      Management    Learning     Management
             |           |             |             |
             |           +-------------+-------------+
             |                         |
             |                     PostgreSQL
             |                      Database
             |                         |
             +-------------------------+
                          |
                   AI-Powered Insights
                          |
                  Smarter Decisions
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

Follow these steps to run the project locally.

### 1. Clone the Repository

```bash
git clone https://github.com/Pragadeshwaran05/CashFlowRescue.git
```

### 2. Navigate to the Project

```bash
cd CashFlowRescue
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Environment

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

Replace the placeholder with your actual Neon PostgreSQL connection string.

⚠️ **Important:** Never upload your `.env` file or database credentials to GitHub.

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

The project is configured for deployment using **Vercel** and **Neon PostgreSQL**.

Deployment steps:

1. Push the project to GitHub.
2. Import the repository into Vercel.
3. Add `DATABASE_URL` under Vercel Project Settings → Environment Variables.
4. Add any other required environment variables.
5. Deploy the application.

---

## 🔐 Security

- Database credentials are managed through environment variables.
- Sensitive files are excluded using `.gitignore`.
- SQLAlchemy manages database interactions.
- Private API keys and passwords should never be committed to public repositories.

---

## 🚀 Future Enhancements

- Advanced AI-based financial rescue recommendations.
- Real-time financial notifications.
- Interactive financial analytics dashboards.
- Automated financial report generation.
- Enhanced predictive models.
- Advanced business performance analysis.

---

## 👨‍💻 Developer

**Pragadeshwaran Esh**

💻 GitHub: [@Pragadeshwaran05](https://github.com/Pragadeshwaran05)

📂 Project: [CashFlow Rescue AI](https://github.com/Pragadeshwaran05/CashFlowRescue)

---

<p align="center">
  💜 <b>Built with Python, AI & Innovation</b>
  <br/>
  ⭐ If you find this project interesting, consider giving it a star!
</p>

