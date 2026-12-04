"""sf-interaction-1: prior-open zones, geometric closed-bar events and bounded episodes."""
from . import structural_contract as old
from ..composition_graph import children
from ..expressions import exact,number
VERSION='sf-interaction-1'
ATOMS=('zone_value','touch','breakout','rejection')
INTERACTIONS=ATOMS+('retest','touch_episodes')
OPERATORS=old.OPERATORS+INTERACTIONS
STRUCTURES=old.STRUCTURES
PIVOTS=old.PIVOTS
SEQUENCES=old.SEQUENCES
CROSS=old.CROSS
SEQUENCE=old.SEQUENCE
FORMULAS=dict(old.FORMULAS,zone_value='prior-open-arithmetic-zone-view-1',touch='prior-open-closed-range-intersection-1',
    breakout='prior-open-same-boundary-close-cross-1',rejection='prior-open-far-edge-and-close-return-1',
    retest='strict-prior-breakout-frozen-zone-return-1',touch_episodes='strict-one-noncontact-rearm-1')
MAX_INTERACTIONS=12
MAX_INTERACTION_DEPTH=2
MAX_RETEST=16
MAX_CONTACT_WINDOW=32
MAX_FROZEN=64
MAX_SIDE=old.MAX_SIDE
MAX_SEARCH=old.MAX_SEARCH
MAX_ORDER=old.MAX_ORDER
MAX_STRUCTURES=old.MAX_STRUCTURES
MAX_OPERATORS=old.MAX_OPERATORS
MAX_DEPTH=old.MAX_DEPTH
MAX_OFFSET=old.MAX_OFFSET
MAX_WINDOW=old.MAX_WINDOW
MAX_TRANSITIONS=old.MAX_TRANSITIONS
MAX_QUERIES=old.MAX_QUERIES
MAX_EXPANSION=old.MAX_EXPANSION
parameters=old.parameters
sides=old.sides

def contains(n,kinds):return n.get('kind') in kinds or any(contains(c,kinds) for c in children(n))
def fixed(n):return n.get('kind') in ('constant','parameter') or n.get('kind') in ('add','sub','mul','div','min','max','abs','convert') and all(fixed(c) for c in children(n))

def normalize(n,params):
    k=n['kind']
    if k not in INTERACTIONS:return old.normalize(n,params)
    common={'kind','formula','instrument','timeframe','sampling','availability'}
    fields={'args','reference'} if k in ATOMS else {'arg','max_lookback','confirmation','invalidation'} if k=='retest' else {'arg','period','boundary','identity_policy'}
    if k=='zone_value':fields|={'component'}
    if k=='touch':fields|={'direction','direction_basis'}
    if k in ('breakout','rejection'):fields|={'direction'}
    exact(n,common|fields)
    if n['formula']!=FORMULAS[k] or n['sampling']!='closed_expected' or n['availability']!='strict_full_window':raise ValueError('unknown interaction formula/policy')
    if k in ATOMS:
        if type(n['args']) is not list or len(n['args'])!=3:raise ValueError('interaction requires level, lower distance, upper distance')
        if n['reference'] not in ('fixed','prior_open','structural'):raise ValueError('explicit prior reference policy required')
        if n['reference']=='fixed' and not all(fixed(a) for a in n['args']):raise ValueError('fixed reference must be timeless arithmetic/parameters')
        structural=contains(n['args'][0],STRUCTURES)
        if structural!=(n['reference']=='structural'):raise ValueError('structural reference identity policy must be explicit')
        def allowed(x):
            if x.get('kind') in ('confirmed_pivot','pivot_at_origin','structural_line'):return
            if contains(x,STRUCTURES) and x.get('kind') in old.OPERATORS+('highest','lowest'):raise ValueError('historical structural level wrappers require explicit freezing outside this variant')
            for c in children(x):allowed(c)
        for a in n['args']:
            if contains(a,INTERACTIONS+SEQUENCES):raise ValueError('interaction/sequence results cannot define a level/width')
            allowed(a)
        for a in n['args'][1:]:
            if a.get('kind')=='constant' and number(a['value'])<0:raise ValueError('negative tolerance')
            if a.get('kind')=='parameter':
                p=params[a['name']]
                if any(number(v)<0 for v in (p['domain'] or [p['value']])):raise ValueError('negative tolerance domain')
        if k=='zone_value' and n['component'] not in ('level','lower','upper'):raise ValueError('zone component required')
        if k=='touch' and (n['direction'] not in ('any','from_above','from_below') or n['direction_basis'] not in ('open','previous_close')):raise ValueError('touch direction/basis')
        if k in ('breakout','rejection') and n['direction'] not in ('up','down'):raise ValueError('explicit up/down direction')
    elif k=='retest':
        if n['arg'].get('kind')!='breakout' or n['arg']['timeframe']!=n['timeframe']:raise ValueError('retest requires a breakout on the analyzed timeframe')
        parameters.options(n['max_lookback'],params,1,MAX_RETEST)
        if n['confirmation'] not in ('contact','close_beyond') or n['invalidation'] not in ('none','opposite_close'):raise ValueError('retest confirmation/invalidation')
    else:
        if n['arg'].get('kind')!='touch' or n['arg']['timeframe']!=n['timeframe']:raise ValueError('episodes require a touch on the same timeframe')
        parameters.options(n['period'],params,1,MAX_CONTACT_WINDOW)
        if n['boundary'] not in ('started','intersecting') or n['identity_policy'] not in ('stable_identity','freeze_window'):raise ValueError('episode boundary/identity')
        if n['identity_policy']=='stable_identity':
            a=n['arg']
            if a['reference']=='prior_open' or a['reference']=='structural' and a['args'][0].get('kind') not in ('confirmed_pivot','pivot_at_origin'):raise ValueError('moving/derived references require freeze_window for episode counts')
    return n

def audit(document):
    count=interactions=structs=seqs=0
    def scan(n,depth=0,interaction_depth=0,inside=False,numeric=False):
        nonlocal count,interactions,structs,seqs
        k=n.get('kind')
        if k in OPERATORS:
            count+=1;inside=True;normalize(n,document['parameters'])
            interactions+=k in INTERACTIONS;structs+=k in STRUCTURES;seqs+=k in SEQUENCES
            depth+=k not in INTERACTIONS;interaction_depth+=k in INTERACTIONS
            if numeric and k in INTERACTIONS+STRUCTURES+SEQUENCES:raise ValueError('interaction/structure/sequence cannot feed numeric sources')
            if count>MAX_OPERATORS or interactions>MAX_INTERACTIONS or structs>MAX_STRUCTURES or seqs>12 or depth>MAX_DEPTH or interaction_depth>MAX_INTERACTION_DEPTH:raise ValueError('combined interaction complexity limit')
            if k in SEQUENCES:
                def native(c):
                    if c.get('kind') in INTERACTIONS and c['kind']!='zone_value' and c['timeframe']!=n['timeframe']:raise ValueError('count/sequence interaction events on their native analyzed timeframe')
                    for child in children(c):native(child)
                native(n['arg'])
        if inside and k in ('price_ref','period_ref','indicator_ref') and n.get('mode')!='closed':raise ValueError('closed observations required')
        for c in children(n):scan(c,depth,interaction_depth,inside,numeric)
    for spec in document['nodes'].values():
        if spec['kind']=='numeric_source':scan(spec['expression'],numeric=True)
    scan(document['expression']);return count

def catalogue():return dict(version=VERSION,operators={k:FORMULAS[k] for k in INTERACTIONS},limits=dict(interactions=MAX_INTERACTIONS,interaction_depth=2,historical_depth=3,total_operators=16,retest=16,contact_window=32,frozen=MAX_FROZEN,combined_records=4096,expansion=4096),
    conventions=dict(knowledge='all level/width expressions evaluated at analyzed candle open',retest='latest prior breakout; frozen zone; full window',episodes='one noncontact observation rearms',zone='arithmetic; no new vector kernel'),
    compositions=dict(TouchCountCandles='CountTrue(Touch(...),N)',TouchCountEpisodes='touch_episodes',proximity='existing abs/sub/div',breakout_filters='existing price/body/range/volume/trend/sequence expressions'))
