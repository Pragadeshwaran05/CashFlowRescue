import pandas as pd


FEATURE_COLUMNS = [
    "income",
    "expenses",
    "receivables",
    "payables",
    "cash_balance",
    "net_cash_flow"
]


def load_data(csv_path):
    """
    Load historical cash-flow data.
    """

    df = pd.read_csv(csv_path)

    if df.empty:
        raise ValueError("Cash-flow dataset is empty.")

    return df


def prepare_features(df):
    """
    Create ML features from cash-flow data.
    """

    df = df.copy()

    required_columns = [
        "income",
        "expenses",
        "receivables",
        "payables",
        "cash_balance"
    ]

    for column in required_columns:

        if column not in df.columns:
            raise ValueError(
                "Missing required column: {}".format(column)
            )

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df = df.dropna(
        subset=required_columns
    )

    # Net cash flow
    df["net_cash_flow"] = (
        df["income"] - df["expenses"]
    )

    return df


def get_features(df):
    """
    Return ML feature matrix.
    """

    return df[FEATURE_COLUMNS]