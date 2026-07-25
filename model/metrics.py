import numpy as np

def evaluate(scores, U_train, patients, items, i_idx, test_sets, K=10):
    """
    scores: (m,n) predicted relevance scores
    U_train: (m,n) binary matrix of items already seen in training (masked out of ranking)
    test_sets: dict PATIENT -> set of held-out ITEM_IDs (ground truth relevant items)
    Returns dict of mean Precision@K, Recall@K, NDCG@K, HitRatio@K across patients that have test items.
    """
    m, n = scores.shape
    masked_scores = scores.copy()
    masked_scores[U_train > 0] = -np.inf  # never re-recommend an item already given to the patient

    precisions, recalls, ndcgs, hits = [], [], [], []

    for row, pat in enumerate(patients):
        truth = test_sets.get(pat)
        if not truth:
            continue
        ranking = np.argsort(masked_scores[row])[::-1][:K]
        recommended_items = [items[j] for j in ranking]

        rel = np.array([1 if it in truth else 0 for it in recommended_items])
        tp = rel.sum()

        precision = tp / K
        recall = tp / len(truth)
        hit = 1.0 if tp > 0 else 0.0

        # NDCG@K (binary relevance)
        discounts = 1.0 / np.log2(np.arange(2, K + 2))
        dcg = (rel * discounts).sum()
        ideal_rel = np.ones(min(len(truth), K))
        idcg = (ideal_rel * discounts[:len(ideal_rel)]).sum()
        ndcg = dcg / idcg if idcg > 0 else 0.0

        precisions.append(precision)
        recalls.append(recall)
        ndcgs.append(ndcg)
        hits.append(hit)

    return {
        'Precision@K': np.mean(precisions),
        'Recall@K': np.mean(recalls),
        'NDCG@K': np.mean(ndcgs),
        'HitRatio@K': np.mean(hits),
        'N_patients_evaluated': len(precisions)
    }
