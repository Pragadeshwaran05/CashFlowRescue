import os
import pickle

import pandas as pd


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

MODEL_PATH = os.path.join(
    BASE_DIR,
    "models",
    "risk_model.pkl"
)


FEATURE_COLUMNS = [
    "income",
    "expenses",
    "receivables",
    "payables",
    "cash_balance",
    "net_cash_flow"
]


def load_risk_model():

    if not os.path.exists(MODEL_PATH):

        raise FileNotFoundError(
            "Risk model not found. "
            "Run train_risk.py first."
        )

    with open(
        MODEL_PATH,
        "rb"
    ) as file:

        return pickle.load(file)


def predict_risk(
    income,
    expenses,
    receivables,
    payables,
    cash_balance
):

    model = load_risk_model()

    net_cash_flow = (
        income - expenses
    )

    data = pd.DataFrame([
        {
            "income": income,
            "expenses": expenses,
            "receivables": receivables,
            "payables": payables,
            "cash_balance": cash_balance,
            "net_cash_flow": net_cash_flow
        }
    ])

    data = data[FEATURE_COLUMNS]

    prediction = model.predict(data)[0]

    probabilities = model.predict_proba(data)[0]

    risk_names = {
        0: "Low",
        1: "Medium",
        2: "High"
    }

    return {
        "risk_level": risk_names[int(prediction)],
        "risk_code": int(prediction),
        "confidence": round(
            float(max(probabilities)) * 100,
            2
        )
    }


if __name__ == "__main__":

    result = predict_risk(
        income=50000,
        expenses=30000,
        receivables=12000,
        payables=8000,
        cash_balance=22000
    )

    print(result)