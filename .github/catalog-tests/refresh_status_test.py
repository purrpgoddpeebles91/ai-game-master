from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'catalog-tools'))
from refresh_status import snapshot,SOURCES
outcomes=dict.fromkeys(SOURCES,'checked'); outcomes['feeds']='partial'; outcomes['java']='retained'
first=snapshot({},'workflow_dispatch',outcomes,'2026-11-28T18:00:00Z')
assert first['lastAutomaticRun'] is None
second=snapshot(first,'schedule',outcomes,'2026-11-28T19:00:00Z')
third=snapshot(second,'workflow_dispatch',outcomes,'2026-11-28T19:10:00Z')
assert second['lastRun']==third['lastAutomaticRun'] and third['trigger']=='workflow_dispatch'
assert third['sources']==outcomes
try:
    snapshot(third,'push',outcomes,'2026-11-28T19:11:00Z')
except ValueError:
    pass
else:
    raise AssertionError('Push must not be recorded as a refresh.')
print('PASS: refresh report preserves last scheduled run and distinguishes manual, partial and failed checks')
