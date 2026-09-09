"""
Trains RoleClassifier on whatever's currently in the jobs table, using
weak_label() as ground truth. Run periodically as more data accumulates:

    cd backend
    python -m scripts.train_role_classifier
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import session_scope
from app.db.models import Job
from app.ml.role_classifier import RoleClassifier, weak_label


def main():
    with session_scope() as db:
        jobs = db.query(Job).all()

    if len(jobs) < 30:
        print(f"Only {len(jobs)} jobs in DB — need at least ~30 for a meaningful fit. "
              f"Run POST /api/ingest/run a few times first.")
        return

    texts, labels = [], []
    for j in jobs:
        label = weak_label(j.title, j.description or "")
        if label:
            texts.append(f"{j.title} {j.description or ''}")
            labels.append(label)

    if len(set(labels)) < 2:
        print("Not enough label diversity yet to train a classifier.")
        return

    clf = RoleClassifier()
    report = clf.train(texts, labels)
    print("Training complete:", report)


if __name__ == "__main__":
    main()
