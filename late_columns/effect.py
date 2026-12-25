# effect of the late columns on a model

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

from late_columns.files import quote_column
from late_columns.report import get_late_columns

MIN_OUTCOMES = 20      # good and bad outcomes needed for a model
MAX_CATEGORIES = 200   # per text column
MAX_ROWS = 10000       # for the models with a single column
N_FOLDS = 5
N_REPEATS = 3
N_BOOTSTRAP = 300


# rows with a good or bad outcome, once with the old and once with the new values
# with keep_open all rows that were open, the model predicts which of them get a bad outcome until the new copy
def load_rows(copies, good, bad, keep_open=False):
    con = copies["con"]
    is_used = "(? or list_contains(?, coalesce(open_rows.outcome, '')))"
    tables = {}
    for table, row in [("old_copy", "old_row"), ("new_copy", "new_row")]:
        # every name with its table, a column of the files can be called outcome as well
        names = ", ".join(f"{table}.{quote_column(column)}" for column in copies["columns"])
        query = f"""
            select {names} from open_rows join {table} on {table}.row_in_file = open_rows.{row}
            where {is_used} order by open_rows.old_row
        """
        tables[table] = con.execute(query, [keep_open, good + bad]).fetch_df()

    query = f"select outcome from open_rows where {is_used} order by old_row"
    outcomes = con.execute(query, [keep_open, good + bad]).fetch_df()["outcome"]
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


def load_features(copies, good, bad, keep_open=False):
    old_rows, new_rows, is_bad = load_rows(copies, good, bad, keep_open)
    old, new, is_category = encode_features(old_rows, new_rows, copies["kinds"])
    return {"columns": copies["columns"], "old": old, "new": new, "is_category": is_category, "is_bad": is_bad}


# scikit-learn 1.9 stops at a column without any value, a constant column is ignored by the model as well
def fit_model(features, is_bad, is_category, seed):
    features = features.copy()
    features[:, np.isnan(features).all(axis=0)] = 0
    model = HistGradientBoostingClassifier(categorical_features=is_category, random_state=seed)
    return model.fit(features, is_bad)


# out-of-fold predictions, mean of the repeats
# train and test features have the same rows but can come from different copies
def cross_validate(train_features, test_features, is_bad, is_category):
    predictions = np.zeros((N_REPEATS, len(is_bad)))
    for seed in range(N_REPEATS):
        folds = StratifiedKFold(N_FOLDS, shuffle=True, random_state=seed)
        for train_idx, test_idx in folds.split(train_features, is_bad):
            model = fit_model(train_features[train_idx], is_bad[train_idx], is_category, seed)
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


# AUC of a model with a single column, once with its old and once with its new values
# the changed columns only, a random sample is enough for them
def evaluate_columns(features, columns):
    rng = np.random.default_rng(42)
    idx = np.sort(rng.permutation(len(features["is_bad"]))[:MAX_ROWS])

    # a rare outcome is lost in a random sample, so all its rows stay
    if features["is_bad"][idx].sum() < MIN_OUTCOMES:
        bad_idx = np.flatnonzero(features["is_bad"])
        other_idx = rng.permutation(np.flatnonzero(~features["is_bad"]))[:MAX_ROWS - len(bad_idx)]
        idx = np.sort(np.concatenate([bad_idx, other_idx]))
    is_bad = features["is_bad"][idx]

    results = {}
    for column in columns:
        i = features["columns"].index(column)
        is_category = features["is_category"][[i]]
        results[column] = {}
        for copy in ["old", "new"]:
            values = features[copy][idx][:, [i]]
            results[column][copy] = compute_auc(is_bad, cross_validate(values, values, is_bad, is_category))
    return results


# all columns, without the late columns, old values, and every changed column alone
# the browser page leaves out the single columns, they take as long as the rest
def measure_effect(copies, report, good, bad, keep_open=False, with_single_columns=True):
    features = load_features(copies, good, bad, keep_open)
    n_rows = len(features["is_bad"])
    n_bad = int(features["is_bad"].sum())
    n_good = n_rows - n_bad
    if min(n_good, n_bad) < MIN_OUTCOMES:
        raise ValueError(f"Not enough outcomes for a model, {n_good} good and {n_bad} bad, at least {MIN_OUTCOMES} each")

    changed = []
    if with_single_columns:
        changed = [result["column"] for result in report["columns"] if result["verdict"] != "stable"]
    return {
        "n_rows": n_rows,
        "n_bad": n_bad,
        "all_columns": evaluate_new_values(features),
        "without_late": evaluate_new_values(features, get_late_columns(report)),
        "old_values": evaluate_old_values(features),
        "single_columns": evaluate_columns(features, changed),
    }
