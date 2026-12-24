import os
import json


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

MODEL_PATH = os.path.join(
    BASE_DIR,
    "models",
    "forecast_model.json"
)


def load_forecast_model():

    if not os.path.exists(MODEL_PATH):

        raise FileNotFoundError(
            "Forecast model not found. "
            "Run train_forecast.py first."
        )

    with open(
        MODEL_PATH,
        "r"
    ) as file:

        return json.load(file)


def predict_forecast(days=7):

    model = load_forecast_model()

    current_balance = model[
        "current_balance"
    ]

    average_net_flow = model[
        "average_net_flow"
    ]

    forecasts = []

    balance = current_balance

    for day in range(1, days + 1):

        balance += average_net_flow

        forecasts.append(
            {
                "day": day,
                "predicted_balance": round(
                    balance,
                    2
                )
            }
        )

    return forecasts


if __name__ == "__main__":

    result = predict_forecast(7)

    for item in result:

        print(
            "Day {}: ₹{:,.2f}".format(
                item["day"],
                item["predicted_balance"]
            )
        )