"""Controlled evaluation of production ranking against labelled examples."""
import asyncio
from collections import Counter
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
from statistics import mean, median
from time import perf_counter
from types import SimpleNamespace
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .community import require_admin
from .crud import get_db
from .events import utcnow
from .matching import RANKING_VERSION, rank_candidates, vision_scores
from .models import MatchEvaluation
from .schemas import MatchRequest

app = APIRouter(prefix='/admin/matching/evaluation', tags=['evaluation'])
_lock = asyncio.Lock()
_fixtures = Path(__file__).with_name('evaluation_cases.json')


def metrics_at(ranked, relevant, k):
    hits = len(set(ranked[:k]) & relevant)
    first = next((index for index, item_id in enumerate(ranked, 1) if item_id in relevant), None)
    return hits / k, hits / len(relevant) if relevant else None, 1 / first if first else 0


def query_image(root, query_id):
    path = (root / f'{query_id}.png').resolve()
    if path.parent != root or not path.is_file() or path.stat().st_size > 5 * 1024 * 1024:
        return []
    data = path.read_bytes()
    return [('image/png', data)] if data.startswith(b'\x89PNG\r\n\x1a\n') else []


async def evaluate(mode='rules'):
    data = json.loads(_fixtures.read_text(encoding='utf-8'))
    as_of = datetime.fromisoformat(data['as_of'])
    root_setting = os.getenv('EVALUATION_IMAGE_DIRECTORY', '').strip()
    root = Path(root_setting).resolve() if root_setting else None
    items = [SimpleNamespace(
        **row, content='', location_text='', latitude=None, longitude=None,
        modify_time=as_of - timedelta(days=row['age_days']), src=f"/images/item-{row['id']}.png",
    ) for row in data['items']]
    details = []
    for entry in data['queries']:
        query = MatchRequest(query_type=entry['query_type'], description=entry['description'])
        started = perf_counter()
        shortlist = [
            item for _, item in rank_candidates(query, (item for item in items if item.type != query.query_type), now=as_of)[:20]
        ]
        visual = None
        if mode == 'hybrid' and root:
            images = query_image(root, entry['id'])
            if images:
                visual = await vision_scores(query.description, images, shortlist, image_root=root)
        ranked = [item.id for _, item in rank_candidates(query, shortlist, visual, now=as_of)]
        precision, recall, reciprocal = metrics_at(ranked, set(entry['relevant']), 3)
        details.append({
            'query': entry['id'], 'mode': 'hybrid' if visual else 'rules',
            'ranked': ranked, 'relevant': entry['relevant'], 'precision': precision,
            'recall': recall, 'reciprocal_rank': reciprocal,
            'duration_ms': round((perf_counter() - started) * 1000, 3),
        })
    positives = [row for row in details if row['relevant']]
    times = [row['duration_ms'] for row in details]
    modes = Counter(row['mode'] for row in details)
    return {
        'dataset_version': data['version'], 'ranking_version': RANKING_VERSION,
        'requested_mode': mode, 'sample_count': len(details), 'positive_queries': len(positives),
        'k': 3, 'precision_at_k': mean(row['precision'] for row in details),
        'recall_at_k': mean(row['recall'] for row in positives),
        'mrr': mean(row['reciprocal_rank'] for row in positives),
        'mode_distribution': dict(modes),
        'fallback_rate': modes['rules'] / len(details) if mode == 'hybrid' else 0,
        'duration_ms': {'min': min(times), 'median': median(times), 'max': max(times)},
        'run_at': utcnow().isoformat() + 'Z', 'details': details,
    }


@app.get('')
def summaries(db: Session = Depends(get_db), admin=Depends(require_admin)):
    return {'reports': [
        json.loads(row.summary_json) for row in db.query(MatchEvaluation).order_by(MatchEvaluation.mode)
    ]}


@app.post('/run')
async def run_evaluation(
    mode: Literal['rules', 'hybrid'] = 'rules', db: Session = Depends(get_db), admin=Depends(require_admin),
):
    if os.getenv('APP_ENV', 'development') != 'development':
        raise HTTPException(403, '请在受控开发环境中运行评测')
    if _lock.locked():
        raise HTTPException(409, '已有评测正在运行')
    async with _lock:
        report = await evaluate(mode)
        db.merge(MatchEvaluation(mode=mode, summary_json=json.dumps(report, ensure_ascii=False)))
        db.commit()
    return report


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['rules', 'hybrid'], default='rules')
    print(json.dumps(asyncio.run(evaluate(parser.parse_args().mode)), ensure_ascii=False, indent=2))
