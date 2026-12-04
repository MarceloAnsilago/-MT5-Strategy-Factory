"""sf-session-selection-1: bounded explicit session selections; frozen A-D delegates."""
from . import interaction_contract as old
from .causal_dataset import MINUTES
from ..expressions import exact,integer
from ..composition_graph import children
from datetime import time
VERSION='sf-session-selection-1'
SELECTIONS=('select_at','time_gate','same_time_volume','session_metric','session_gate')
OPERATORS=old.OPERATORS+SELECTIONS
FRAMES=tuple(MINUTES)
FORMULAS=dict(old.FORMULAS,select_at='whole-expression-at-exact-session-slot-end-1',time_gate='native-closed-open-time-membership-1',same_time_volume='prior-session-comparable-volume-mean-excluding-current-1')
FORMULAS.update(session_metric='scheduled-session-time-at-native-close-1',session_gate='native-open-relative-session-window-1')
METRICS=('elapsed_seconds','remaining_seconds','trading_elapsed_seconds','trading_remaining_seconds','bars_since_open','bars_until_close')
for _name in ('INTERACTIONS','ATOMS','STRUCTURES','PIVOTS','SEQUENCES','CROSS','SEQUENCE','MAX_RETEST','MAX_CONTACT_WINDOW','MAX_FROZEN','MAX_SIDE','MAX_SEARCH','MAX_ORDER','MAX_STRUCTURES','MAX_OPERATORS','MAX_DEPTH','MAX_OFFSET','MAX_WINDOW','MAX_TRANSITIONS','MAX_QUERIES','MAX_EXPANSION','parameters','sides','contains'):
    globals()[_name]=getattr(old,_name)
MAX_SESSIONS=16
MAX_MEMBERS=16

def clock(s):
    if type(s) is not str or len(s)!=5 or s[2]!=':':raise ValueError('HH:MM required')
    t=time.fromisoformat(s)
    if t.strftime('%H:%M')!=s:raise ValueError('HH:MM required')
    return t

def selector(s):
    if type(s) is not dict:raise ValueError('explicit selector required')
    k=s.get('by')
    if k=='open_time':
        exact(s,{'by','time','day_offset','fold'});clock(s['time']);integer(s['day_offset'],-1,1)
        if s['fold'] is not None:integer(s['fold'],0,1)
    elif k=='ordinal':exact(s,{'by','ordinal','segment'});integer(s['ordinal'],1,4096);integer(s['segment'],0,8)
    elif k in ('last_scheduled','last_closed'):exact(s,{'by'})
    else:raise ValueError('unknown session selector')

def normalize(n,params):
    k=n['kind']
    if k not in SELECTIONS:return old.normalize(n,params)
    common={'kind','formula','instrument','timeframe','sampling','availability'}
    fields={'arg','session','selector'} if k=='select_at' else {'arg','sessions','match','eligible'} if k=='same_time_volume' else {'basis','times','ordinals','windows','weekdays'} if k=='time_gate' else {'metric'} if k=='session_metric' else {'metric','start','end'}
    exact(n,common|fields)
    if n['formula']!=FORMULAS[k] or n['sampling']!='closed_expected' or n['availability']!='strict_full_window':raise ValueError('unknown selection formula/policy')
    if n['timeframe'] not in FRAMES:raise ValueError('intraday native timeframe required')
    if k=='select_at':integer(n['session'],0,MAX_SESSIONS);selector(n['selector'])
    elif k=='same_time_volume':
        integer(n['sessions'],1,MAX_SESSIONS)
        if n['match'] not in ('open_time','ordinal') or n['eligible']!='all_previous_scheduled_sessions_strict':raise ValueError('explicit strict comparable sessions policy')
        if n['arg'].get('kind')!='series_ref':raise ValueError('volume must be a direct registered volume-source buffer')
    elif k in ('session_metric','session_gate'):
        if n['metric'] not in METRICS:raise ValueError('explicit session metric required')
        if k=='session_gate':
            integer(n['start'],0,172800);integer(n['end'],1,172801)
            if n['start']>=n['end']:raise ValueError('ordered relative window required')
    else:
        if n['basis']!='native_closed_bar_open':raise ValueError('explicit native opening-time basis required')
        for field in ('times','ordinals','windows','weekdays'):
            if type(n[field]) is not list or len(n[field])>MAX_MEMBERS:raise ValueError('bounded discrete gate list required')
        if len(n['times'])+len(n['ordinals'])+len(n['windows'])>MAX_MEMBERS:raise ValueError('joint gate member limit')
        for t in n['times']:clock(t)
        for o in n['ordinals']:integer(o,1,4096)
        for d in n['weekdays']:integer(d,0,6)
        for w in n['windows']:
            exact(w,{'start','end'});clock(w['start']);clock(w['end'])
            if w['start']==w['end']:raise ValueError('empty/full-day ambiguous window')
        for f in ('times','ordinals','weekdays'):
            if len(set(n[f]))!=len(n[f]):raise ValueError('duplicate gate member')
    return n

def audit(document):
    count=0
    def scan(n,depth=0,inside=False,numeric=False):
        nonlocal count
        k=n.get('kind')
        if k in OPERATORS:
            count+=1;depth+=k not in INTERACTIONS;inside=True;normalize(n,document['parameters'])
            if count>16 or depth>3:raise ValueError('joint selection/operator depth/count limit')
            if numeric and k in SELECTIONS:raise ValueError('selectors cannot feed recursive indicators')
            if k in STRUCTURES and any(contains(c,SELECTIONS) for c in children(n)):raise ValueError('discrete selectors cannot define a structural sampling series')
            if k in SEQUENCES:
                def native(x):
                    if x.get('kind') in ('time_gate','session_gate')+INTERACTIONS and x.get('kind')!='zone_value' and x['timeframe']!=n['timeframe']:raise ValueError('native event sampling required')
                    for c in children(x):native(c)
                native(n['arg'])
        if inside and k in ('price_ref','period_ref','indicator_ref') and n.get('mode')!='closed':raise ValueError('closed selection operands required')
        for c in children(n):scan(c,depth,inside,numeric)
    for s in document['nodes'].values():
        if s['kind']=='numeric_source':scan(s['expression'],numeric=True)
    scan(document['expression'])
    # The frozen audit traverses unknown wrappers and still counts A-D globally.
    old.audit(document)
    return count

def catalogue():return dict(version=VERSION,operators={k:FORMULAS[k] for k in SELECTIONS},limits=dict(previous_sessions=16,gate_members=16,ordinal=4096,session_plan_observations=4096,total_operators=16,depth=3,combined_records=4096,expansion=4096),indexing='ordinals one-based; segment zero means whole session, 1..8 explicit segment',windows='civil local, start inclusive/end exclusive; overnight explicit start>end',session='latest started scheduled session; zero=current reference, positive=previous scheduled sessions',metrics=list(METRICS),sampling='metrics at native close; relative gates at native open, emitted only at its close; civil gates use local opening weekday',comparable_volume='direct registered shift-one volume buffer; all previous scheduled sessions, current excluded; open_time fold matches current fold',types='sf-types-9 adds duration_seconds; counts retain explicit observation role')
