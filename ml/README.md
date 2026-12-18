# MindScribe ML

The topic classifier, discourse classifier, and importance ranker are trained here and saved in `artifacts/`.

```powershell
backend\.venv\Scripts\python.exe ml\training\train_classifiers.py
```

Each model is a TF-IDF logistic regression trained with NumPy. scikit-learn is listed in the backend requirements, but its compiled module is blocked by Windows application control on this PC, so the running app uses the NumPy models.

The holdout sentences are written separately from the training sentences. The latest scores are in `artifacts/metrics.json`. The topic model is good at lecture cues such as “for example” and “in summary”. It is not a general subject-matter model.

Whisper base is downloaded by faster-whisper the first time a recording is processed. It is a published checkpoint. This project does not train it.
