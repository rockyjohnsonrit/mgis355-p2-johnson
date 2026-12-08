# Hitter pay range calculator (MGIS 355 Project 2)

- **App:** TODO (student): Streamlit Community Cloud link
- **Video:** TODO (student): link
- **One line:** For a front-office analyst deciding what to offer a hitter for 2027: two models (stats only, and stats plus last year's pay) give a typical salary and range, and the app flags an ask more than 1.5x the expected salary.

Files: `build_season_values.py` (past-season records for the pay-versus-worth chart), `build_defense.py` (defence note and check), `cards.py` (card and gauge layout), `app.py` (Streamlit app; loads the saved models, never trains), `model.ipynb` (load, check, split, baselines, models, evaluation, checks, saves `model.joblib` and `model_info.json`), `model_card.md`, `data.md`, `verification.md`, `disclosure.md`, `data/` (master table and the files the notebook and app read).

Run locally from this folder: `pip install -r requirements.txt`, then `streamlit run app.py`. To re-run the notebook: `jupyter nbconvert --to notebook --execute model.ipynb` (about 30 seconds, same numbers each time). Versions are pinned because a saved model only loads under the scikit-learn version that saved it (1.6.1); use Python 3.12 (in Streamlit Community Cloud: Advanced settings, Python version).
