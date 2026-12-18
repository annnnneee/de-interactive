# Запуск

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m ipykernel install --prefix .venv --name de-interactive --display-name "Python (ДЗ 8)"
```

Открой `analysis.ipynb` в VS Code, выбери Python из `.venv` проекта и нажми **Run All**. В ноутбуке сохранятся результаты всех расчётов.

Для проверки через терминал:

```bash
python scripts/run_notebook.py
```

В `data/` уже приложены все данные. Повторно готовить их из предыдущих ДЗ не требуется.
