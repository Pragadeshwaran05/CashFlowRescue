import os
import pickle

from feature_engineering import (
    load_data,
    prepare_features,
    get_features
)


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
    "risk_model.pkl"
)


def create_risk_label(df):
    """
    Create simple risk labels.

    0 = Low risk
    1 = Medium risk
    2 = High risk
    """

    labels = []

    for _, row in df.iterrows():

        cash = row["cash_balance"]

        net_flow = row["net_cash_flow"]

        if cash < 10000 or net_flow < -5000:

            labels.append(2)

        elif cash < 20000 or net_flow < 0:

            labels.append(1)

        else:

            labels.append(0)

    return labels


def train():

    print("Loading cash-flow data...")

    df = load_data(DATA_PATH)

    df = prepare_features(df)

    X = get_features(df)

    y = create_risk_label(df)

    print("Training risk model...")

    from sklearn.ensemble import RandomForestClassifier

    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42
    )

    model.fit(X, y)

    os.makedirs(
        MODEL_DIR,
        exist_ok=True
    )

    with open(
        MODEL_PATH,
        "wb"
    ) as file:

        pickle.dump(
            model,
            file
        )

    print(
        "Risk model created:"
    )

    print(MODEL_PATH)


if __name__ == "__main__":
    train()