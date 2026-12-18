import os
from pathlib import Path
import sys

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
os.environ['JUPYTER_PATH'] = str(Path(sys.prefix) / 'share/jupyter')
path = ROOT / 'analysis.ipynb'
notebook = nbformat.read(path, as_version=4)
client = NotebookClient(notebook, timeout=180, kernel_name='de-interactive', resources={'metadata': {'path': str(ROOT)}})
client.execute()
nbformat.validate(notebook)
assert all(c.execution_count is not None for c in notebook.cells if c.cell_type == 'code')
assert not any(o.output_type == 'error' for c in notebook.cells if c.cell_type == 'code' for o in c.outputs)
nbformat.write(notebook, path)
print('Все ячейки выполнены без ошибок:', path.name)
for cell in reversed(notebook.cells):
    if cell.cell_type == 'code':
        for output in cell.outputs:
            if output.output_type == 'stream':
                print(output.text)
        break
