import os
import json

import pandas as pd


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

DATA_PATH = os.path.join(
    BASE_DIR,
    "data",
    "cashflow_data.csv"
)

MODEL_DIR = os.path.join(
    BASE_DIR,
    "models"
)

MODEL_PATH = os.path.join(
    MODEL_DIR,
    "forecast_model.json"
)


def train():

    print("Loading cash-flow data...")

    df = pd.read_csv(DATA_PATH)

    if df.empty:
        raise ValueError(
            "Cash-flow dataset is empty."
        )

    df["income"] = pd.to_numeric(
        df["income"],
        errors="coerce"
    )

    df["expenses"] = pd.to_numeric(
        df["expenses"],
        errors="coerce"
    )

    df["cash_balance"] = pd.to_numeric(
        df["cash_balance"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "income",
            "expenses",
            "cash_balance"
        ]
    )

    df["net_cash_flow"] = (
        df["income"] - df["expenses"]
    )

    recent = df.tail(7)

    average_income = float(
        recent["income"].mean()
    )

    average_expenses = float(
        recent["expenses"].mean()
    )

    average_net_flow = float(
        recent["net_cash_flow"].mean()
    )

    current_balance = float(
        df.iloc[-1]["cash_balance"]
    )

    model_data = {

        "average_income": round(
            average_income,
            2
        ),

        "average_expenses": round(
            average_expenses,
            2
        ),

        "average_net_flow": round(
            average_net_flow,
            2
        ),

        "current_balance": round(
            current_balance,
            2
        ),

        "training_rows": int(
            len(df)
        )
    }

    os.makedirs(
        MODEL_DIR,
        exist_ok=True
    )

    with open(
        MODEL_PATH,
        "w"
    ) as file:

        json.dump(
            model_data,
            file,
            indent=4
        )

    print(
        "Forecast model created:"
    )

    print(MODEL_PATH)


if __name__ == "__main__":
    train()