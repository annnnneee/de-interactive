import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
from zipfile import ZipFile

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]

def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--previous', type=Path, default=ROOT.parent)
    parser.add_argument('--csv', type=Path, default=Path.home() / 'Downloads/it_vacancies_2024.csv')
    args = parser.parse_args()
    archive = args.previous / 'lakehouse/artifacts/catalog-silver-gold-20261209-200756-e32652.zip'
    run = args.previous / 'streaming/results/20261214-104247-67713d'
    source_sha = sha(args.csv)
    assert source_sha == '303db922b541e4440906f5a7e8be32fb55e8808f950ffddb8c272f1548212a65'
    with ZipFile(archive) as z:
        manifest = json.loads(z.read('manifest.json'))
        files = [f for f in manifest['files'] if '/silver/vacancies/data/' in f['path']]
        tables = []
        for f in files:
            raw = z.read(f['path'])
            assert hashlib.sha256(raw).hexdigest() == f['sha256']
            tables.append(pq.read_table(io.BytesIO(raw)).to_pandas())
        silver = pd.concat(tables, ignore_index=True)
        metadata_name = next(n for n in z.namelist() if '/silver/' in n and '/00002-' in n)
        metadata = json.loads(z.read(metadata_name))
        snapshot = next(s for s in metadata['snapshots'] if s['snapshot-id'] == metadata['current-snapshot-id'])
        assert len(files) == int(snapshot['summary']['total-data-files']) == 10
        assert int(snapshot['summary']['total-delete-files']) == 0
        assert len(silver) == int(snapshot['summary']['total-records']) == 3892
    assert silver.vacancy_id.is_unique
    ids = set(silver.vacancy_id)
    with args.csv.open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if int(r['vacancy_id']) in ids]
    descriptions = pd.DataFrame(rows)[['vacancy_id', 'description']]
    descriptions['vacancy_id'] = descriptions.vacancy_id.astype('int64')
    segment = silver.merge(descriptions, on='vacancy_id', how='left', validate='one_to_one')
    assert len(segment) == 3892 and segment.description.notna().all()
    batch = json.loads((run / 'source_batch.json').read_text())
    indexed = segment.set_index('vacancy_id')
    for r in batch:
        assert indexed.at[r['vacancy_id'], 'description'] == r['description']
        assert indexed.at[r['vacancy_id'], 'name'] == r['name']
    (ROOT / 'data').mkdir(exist_ok=True)
    segment.to_parquet(ROOT / 'data/segment.parquet', index=False)
    shutil.copy2(run / 'answers.csv', ROOT / 'data/answers.csv')
    evidence = {
        'silver_run': manifest['run_id'],
        'silver_snapshot': metadata['current-snapshot-id'],
        'silver_rows': len(segment),
        'silver_files': files,
        'archive_sha256': sha(archive),
        'source_csv_sha256': source_sha,
        'description_source': 'Исходный CSV ДЗ 6, соединение по vacancy_id с полным Silver',
        'descriptions_match_hw7_batch': True,
        'answers_run': run.name,
        'files': {name: sha(ROOT / 'data' / name) for name in ['segment.parquet', 'answers.csv']},
    }
    (ROOT / 'evidence').mkdir(exist_ok=True)
    (ROOT / 'evidence/provenance.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2)+'\n')
    print('Silver:', len(segment), 'вакансии, ответов:', len(pd.read_csv(ROOT / 'data/answers.csv')))
    print('Контрольные суммы исходных данных и совпадение с батчем ДЗ 7 проверены')

if __name__ == '__main__':
    main()
