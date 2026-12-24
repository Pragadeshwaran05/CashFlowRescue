import os
import joblib
import numpy as np

from sklearn.ensemble import RandomForestClassifier
from sklearn.multioutput import MultiOutputClassifier


MODEL_PATH = os.path.join(
    os.path.dirname(__file__),
    "recommendation_model.pkl"
)


# =========================================================
# ACTIONS
# =========================================================

ACTION_NAMES = [
    "COLLECT_RECEIVABLES",
    "NEGOTIATE_SUPPLIER_PAYMENTS",
    "REDUCE_DISCRETIONARY_EXPENSES",
    "PROTECT_PAYROLL",
    "REDUCE_OPERATING_COSTS"
]


# =========================================================
# TRAINING DATA
#
# The model learns from financial situations and the
# appropriate rescue actions.
# =========================================================

def build_training_data():

    X = []
    Y = []

    rng = np.random.default_rng(42)

    for _ in range(5000):

        income = rng.uniform(
            50000,
            1000000
        )

        expenses = rng.uniform(
            30000,
            1000000
        )

        receivables = rng.uniform(
            0,
            500000
        )

        payables = rng.uniform(
            0,
            500000
        )

        cash_balance = rng.uniform(
            10000,
            1000000
        )

        payroll = rng.uniform(
            20000,
            400000
        )

        supplier_cost = rng.uniform(
            0,
            300000
        )

        operating_cost = rng.uniform(
            0,
            200000
        )


        net_cash = (
            income
            - expenses
        )

        burn_ratio = (
            expenses /
            max(income, 1)
        )

        receivable_ratio = (
            receivables /
            max(income, 1)
        )

        payable_ratio = (
            payables /
            max(expenses, 1)
        )


        features = [
            income,
            expenses,
            receivables,
            payables,
            cash_balance,
            payroll,
            supplier_cost,
            operating_cost,
            net_cash,
            burn_ratio,
            receivable_ratio,
            payable_ratio
        ]

        X.append(features)


        actions = [
            0,  # collect receivables
            0,  # supplier
            0,  # discretionary
            0,  # payroll
            0   # operating
        ]


        # -------------------------------------------------
        # COLLECTION ACTION
        # -------------------------------------------------

        if receivables > income * 0.20:
            actions[0] = 1


        # -------------------------------------------------
        # SUPPLIER ACTION
        # -------------------------------------------------

        if payables > income * 0.15:
            actions[1] = 1


        # -------------------------------------------------
        # DISCRETIONARY EXPENSE ACTION
        # -------------------------------------------------

        if expenses > income:
            actions[2] = 1


        # -------------------------------------------------
        # PAYROLL ACTION
        # -------------------------------------------------

        if payroll > expenses * 0.35:
            actions[3] = 1


        # -------------------------------------------------
        # OPERATING COST ACTION
        # -------------------------------------------------

        if operating_cost > expenses * 0.15:
            actions[4] = 1


        # -------------------------------------------------
        # Ensure every row has at least one action
        # -------------------------------------------------

        if sum(actions) == 0:

            if net_cash < 0:
                actions[2] = 1
            else:
                actions[0] = 1


        Y.append(actions)


    return (
        np.array(X),
        np.array(Y)
    )


# =========================================================
# TRAIN MODEL
# =========================================================

def train_recommendation_model():

    X, Y = build_training_data()


    model = MultiOutputClassifier(
        RandomForestClassifier(
            n_estimators=150,
            max_depth=12,
            random_state=42,
            class_weight="balanced"
        )
    )


    model.fit(X, Y)


    joblib.dump(
        model,
        MODEL_PATH
    )


    return model


# =========================================================
# LOAD MODEL
# =========================================================

def load_model():

    if not os.path.exists(MODEL_PATH):

        return train_recommendation_model()


    return joblib.load(
        MODEL_PATH
    )


# =========================================================
# PREDICT RECOMMENDATIONS
# =========================================================

def predict_recommendations(

    income,
    expenses,
    receivables,
    payables,
    cash_balance,
    payroll,
    supplier_cost,
    operating_cost

):

    model = load_model()


    net_cash = (
        income -
        expenses
    )


    burn_ratio = (
        expenses /
        max(income, 1)
    )


    receivable_ratio = (
        receivables /
        max(income, 1)
    )


    payable_ratio = (
        payables /
        max(expenses, 1)
    )


    features = np.array([[
        income,
        expenses,
        receivables,
        payables,
        cash_balance,
        payroll,
        supplier_cost,
        operating_cost,
        net_cash,
        burn_ratio,
        receivable_ratio,
        payable_ratio
    ]])


    prediction = model.predict(
        features
    )[0]


    # =====================================================
    # ACTION PROBABILITIES
    # =====================================================

    probabilities = []


    for estimator in model.estimators_:

        try:

            probability = estimator.predict_proba(
                features
            )[0]

            if len(probability) > 1:
                probabilities.append(
                    probability[1]
                )
            else:
                probabilities.append(
                    0
                )

        except Exception:

            probabilities.append(0)


    recommendations = []


    for index, probability in enumerate(
        probabilities
    ):

        if prediction[index] == 1:

            recommendations.append({

                "action":
                    ACTION_NAMES[index],

                "confidence":
                    round(
                        float(probability) * 100,
                        1
                    )

            })


    recommendations.sort(

        key=lambda item:
        item["confidence"],

        reverse=True
    )


    return recommendations