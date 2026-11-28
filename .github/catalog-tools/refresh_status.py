"""Publish a small non-sensitive report after a catalog refresh reaches its end."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SOURCES = ('feeds','wikidata','fantasy','java','fiction','opengamedb','mame','publications')
STATES = {'checked','partial','retained'}

def snapshot(previous, trigger, outcomes, now):
    if trigger not in ('schedule', 'workflow_dispatch') or set(outcomes) != set(SOURCES) or not set(outcomes.values()) <= STATES:
        raise ValueError('Unexpected refresh report')
    return {'lastRun': now, 'trigger': trigger, 'sources': outcomes,
            'lastAutomaticRun': now if trigger == 'schedule' else previous.get('lastAutomaticRun')}

if __name__ == '__main__':
    destination = Path('catalog/refresh-status.json')
    previous = json.loads(destination.read_text()) if destination.exists() else {}
    values = dict(item.split('=', 1) for item in sys.argv[2:])
    result = snapshot(previous, sys.argv[1], values, datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    temporary = destination.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, separators=(',',':')) + '\n')
    temporary.replace(destination)
