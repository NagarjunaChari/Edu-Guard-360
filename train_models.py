import os
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report
)


# ============================================================
# 1. LOAD ML DATASET
# ============================================================

data_path = os.path.join(
    "data",
    "ml_training_dataset.csv"
)

df = pd.read_csv(data_path)

print("Dataset loaded successfully!")
print(f"Dataset shape: {df.shape}")


# ============================================================
# 2. DEFINE FEATURES AND TARGET
# ============================================================

# student_id is an identifier, not a useful ML feature.
#
# mid2_average_percentage is the future outcome used to
# create the risk target, so it MUST NOT be given to the model.

X = df.drop(
    columns=[
        "student_id",
        "mid2_average_percentage",
        "risk_level"
    ]
)

y = df["risk_level"]


print("\nFeatures used by the models:")
for column in X.columns:
    print("-", column)


# ============================================================
# 3. TRAIN / TEST SPLIT
# ============================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

print("\nTraining samples:", len(X_train))
print("Testing samples:", len(X_test))


# ============================================================
# 4. DEFINE MODELS
# ============================================================

models = {

    "Logistic Regression": Pipeline([
        (
            "scaler",
            StandardScaler()
        ),
        (
            "model",
            LogisticRegression(
                max_iter=2000,
                random_state=42
            )
        )
    ]),

    "Decision Tree": DecisionTreeClassifier(
        max_depth=5,
        min_samples_split=10,
        random_state=42
    ),

    "Random Forest": RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        min_samples_split=5,
        random_state=42,
        n_jobs=-1
    )
}


# ============================================================
# 5. TRAIN AND EVALUATE
# ============================================================

results = []

trained_models = {}

for model_name, model in models.items():

    print("\n========================================")
    print(model_name)
    print("========================================")

    # Train
    model.fit(X_train, y_train)

    # Predict
    y_pred = model.predict(X_test)

    # Metrics
    accuracy = accuracy_score(
        y_test,
        y_pred
    )

    precision = precision_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0
    )

    recall = recall_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0
    )

    f1 = f1_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0
    )

    print(f"Accuracy : {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall   : {recall:.4f}")
    print(f"F1 Score : {f1:.4f}")

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            y_pred,
            zero_division=0
        )
    )

    results.append({
        "Model": model_name,
        "Accuracy": accuracy,
        "Precision": precision,
        "Recall": recall,
        "F1 Score": f1
    })

    trained_models[model_name] = model


# ============================================================
# 6. SAVE MODEL RESULTS
# ============================================================

results_df = pd.DataFrame(results)

print("\n========================================")
print("MODEL COMPARISON")
print("========================================")

print(
    results_df.to_string(index=False)
)


# ============================================================
# 7. SAVE TRAINED MODELS
# ============================================================

model_dir = "models"

os.makedirs(
    model_dir,
    exist_ok=True
)

joblib.dump(
    trained_models["Logistic Regression"],
    os.path.join(
        model_dir,
        "logistic_regression.pkl"
    )
)

joblib.dump(
    trained_models["Decision Tree"],
    os.path.join(
        model_dir,
        "decision_tree.pkl"
    )
)

joblib.dump(
    trained_models["Random Forest"],
    os.path.join(
        model_dir,
        "random_forest.pkl"
    )
)


# ============================================================
# 8. SAVE FEATURE INFORMATION
# ============================================================

joblib.dump(
    list(X.columns),
    os.path.join(
        model_dir,
        "feature_columns.pkl"
    )
)


# ============================================================
# FINISHED
# ============================================================

print("\n========================================")
print("Training completed successfully!")
print("========================================")

print("\nSaved models:")
print("- models/logistic_regression.pkl")
print("- models/decision_tree.pkl")
print("- models/random_forest.pkl")
print("- models/feature_columns.pkl")