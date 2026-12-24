# effect of the late columns on a model

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

from late_columns.files import quote_column

MIN_OUTCOMES = 20      # good and bad outcomes needed for a model
MAX_CATEGORIES = 200   # per text column
N_FOLDS = 5
N_REPEATS = 3
N_BOOTSTRAP = 300


# rows with a good or bad outcome, once with the old and once with the new values
def load_rows(copies, good, bad):
    con = copies["con"]
    tables = {}
    for table, row in [("old_copy", "old_row"), ("new_copy", "new_row")]:
        # every name with its table, a column of the files can be called outcome as well
        names = ", ".join(f"{table}.{quote_column(column)}" for column in copies["columns"])
        query = f"""
            select {names} from new_outcomes join {table} on {table}.row_in_file = new_outcomes.{row}
            where list_contains(?, new_outcomes.outcome) order by new_outcomes.old_row
        """
        tables[table] = con.execute(query, [good + bad]).fetch_df()

    query = "select outcome from new_outcomes where list_contains(?, outcome) order by old_row"
    outcomes = con.execute(query, [good + bad]).fetch_df()["outcome"]
    is_bad = outcomes.isin(bad).to_numpy()
    return tables["old_copy"], tables["new_copy"], is_bad


# columns as numbers, the same category gets the same number in both copies
def encode_features(old_rows, new_rows, kinds):
    old_features = []
    new_features = []
    is_category = []
    for column in old_rows.columns:
        old, new = old_rows[column], new_rows[column]

        # days
        if kinds[column] == "date":
            start = np.datetime64("2000-01-01")
            old = (old - start).dt.days
            new = (new - start).dt.days

        # most frequent categories, rare and empty ones share the last number
        if kinds[column] == "text":
            counts = old.value_counts().add(new.value_counts(), fill_value=0).sort_values(ascending=False)
            numbers = {category: i for i, category in enumerate(counts.index[:MAX_CATEGORIES])}
            old = old.map(numbers).fillna(MAX_CATEGORIES)
            new = new.map(numbers).fillna(MAX_CATEGORIES)

        old_features.append(old.astype(float).to_numpy())
        new_features.append(new.astype(float).to_numpy())
        is_category.append(kinds[column] == "text")
    return np.column_stack(old_features), np.column_stack(new_features), np.array(is_category)


def load_features(copies, good, bad):
    old_rows, new_rows, is_bad = load_rows(copies, good, bad)
    old, new, is_category = encode_features(old_rows, new_rows, copies["kinds"])
    return {"columns": copies["columns"], "old": old, "new": new, "is_category": is_category, "is_bad": is_bad}


# out-of-fold predictions, mean of the repeats
# train and test features have the same rows but can come from different copies
def cross_validate(train_features, test_features, is_bad, is_category):
    predictions = np.zeros((N_REPEATS, len(is_bad)))
    for seed in range(N_REPEATS):
        folds = StratifiedKFold(N_FOLDS, shuffle=True, random_state=seed)
        for train_idx, test_idx in folds.split(train_features, is_bad):
            model = HistGradientBoostingClassifier(categorical_features=is_category, random_state=seed)
            model.fit(train_features[train_idx], is_bad[train_idx])
            predictions[seed, test_idx] = model.predict_proba(test_features[test_idx])[:, 1]
    return predictions.mean(axis=0)


# AUC with bootstrap 95% interval
def compute_auc(is_bad, predictions):
    rng = np.random.default_rng(42)
    values = []
    for _ in range(N_BOOTSTRAP):
        idx = rng.integers(0, len(is_bad), len(is_bad))
        if 0 < is_bad[idx].sum() < len(idx):
            values.append(roc_auc_score(is_bad[idx], predictions[idx]))
    lower, upper = np.percentile(values, [2.5, 97.5])
    auc = roc_auc_score(is_bad, predictions)
    return [round(float(auc), 3), round(float(lower), 3), round(float(upper), 3)]


# trained on the new values, tested on the new and on the old values
# only the old values are known when the model is used
def evaluate_new_values(features, excluded=()):
    keep = np.array([column not in excluded for column in features["columns"]])
    old = features["old"][:, keep]
    new = features["new"][:, keep]
    is_category = features["is_category"][keep]
    is_bad = features["is_bad"]
    return {
        "test_new": compute_auc(is_bad, cross_validate(new, new, is_bad, is_category)),
        "test_old": compute_auc(is_bad, cross_validate(new, old, is_bad, is_category)),
    }


# trained and tested on the old values
def evaluate_old_values(features):
    old = features["old"]
    is_bad = features["is_bad"]
    return compute_auc(is_bad, cross_validate(old, old, is_bad, features["is_category"]))


# all columns, without the late columns, old values
def measure_effect(copies, late, good, bad):
    features = load_features(copies, good, bad)
    n_rows = len(features["is_bad"])
    n_bad = int(features["is_bad"].sum())
    n_good = n_rows - n_bad
    if min(n_good, n_bad) < MIN_OUTCOMES:
        raise ValueError(f"Not enough outcomes for a model, {n_good} good and {n_bad} bad, at least {MIN_OUTCOMES} each")

    return {
        "n_rows": n_rows,
        "n_bad": n_bad,
        "all_columns": evaluate_new_values(features),
        "without_late": evaluate_new_values(features, late),
        "old_values": evaluate_old_values(features),
    }
