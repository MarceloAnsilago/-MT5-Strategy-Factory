"""sf-structural-1: closed confirmation events, bounded references and observation-axis lines."""
from . import sequence_contract as old
from ..composition_graph import children
from ..expressions import exact
VERSION='sf-structural-1'
PIVOTS=('pivot_high','pivot_low','fractal_high','fractal_low')
STRUCTURES=PIVOTS+('confirmed_pivot','pivot_at_origin','structural_line')
OPERATORS=old.OPERATORS+STRUCTURES
SEQUENCES=old.SEQUENCES
CROSS=old.CROSS
SEQUENCE=old.SEQUENCE
FORMULAS=dict(old.FORMULAS,**{k:'strict-pivot-high-1' if k.endswith('high') else 'strict-pivot-low-1' for k in PIVOTS},
    confirmed_pivot='strict-full-confirmation-window-nth-1',pivot_at_origin='confirmed-explicit-origin-reference-1',structural_line='confirmed-origin-observation-axis-line-1')
MAX_SIDE=8
MAX_SEARCH=64
MAX_ORDER=8
MAX_STRUCTURES=12
MAX_OPERATORS=old.MAX_OPERATORS
MAX_DEPTH=old.MAX_DEPTH
MAX_OFFSET=old.MAX_OFFSET
MAX_WINDOW=old.MAX_WINDOW
MAX_TRANSITIONS=old.MAX_TRANSITIONS
MAX_QUERIES=old.MAX_QUERIES
MAX_EXPANSION=old.MAX_EXPANSION
parameters=old.parameters

def normalize(n,params):
    k=n['kind']
    if k not in STRUCTURES:return old.normalize(n,params)
    common={'kind','formula','instrument','timeframe','sampling','availability'}
    fields={'arg','left','right','equality'} if k in ('pivot_high','pivot_low') else {'arg','equality'} if k in PIVOTS else {'arg','order','max_lookback'} if k=='confirmed_pivot' else {'arg','origin_offset'} if k=='pivot_at_origin' else {'args','axis','target_offset','output'}
    exact(n,common|fields)
    if n['formula']!=FORMULAS[k] or n['sampling']!='closed_expected' or n['availability']!='strict_full_window':raise ValueError('unknown structural policy/formula')
    if k in PIVOTS:
        if n['equality']!='strict':raise ValueError('unsupported plateau/tie policy')
        if not k.startswith('fractal'):
            for key in ('left','right'):parameters.options(n[key],params,1,MAX_SIDE)
    elif k in ('confirmed_pivot','pivot_at_origin'):
        if n['arg'].get('kind') not in PIVOTS:raise ValueError('confirmed reference requires an explicit pivot descriptor')
        if k=='confirmed_pivot':parameters.options(n['order'],params,1,MAX_ORDER);parameters.options(n['max_lookback'],params,0,MAX_SEARCH)
        else:parameters.options(n['origin_offset'],params,0,MAX_SEARCH)
    else:
        if type(n['args']) is not list or len(n['args'])!=2 or any(x.get('kind') not in ('confirmed_pivot','pivot_at_origin') for x in n['args']):raise ValueError('line requires two confirmed references')
        if n['axis']!='observations' or n['output'] not in ('value','slope'):raise ValueError('explicit observation axis/value or slope required')
        if n['args'][0]==n['args'][1]:raise ValueError('coincident line points')
        parameters.options(n['target_offset'],params,0,MAX_OFFSET)
    return n

def sides(n,params,maximum=False):
    if n['kind'].startswith('fractal'):return 2,2
    return tuple(max(parameters.options(n[key],params,1,MAX_SIDE)) if maximum else parameters.resolve(n[key],params) for key in ('left','right'))

def audit(document):
    count=structs=seqs=0
    def scan(n,depth=0,inside=False,numeric=False):
        nonlocal count,structs,seqs
        k=n.get('kind')
        if k in OPERATORS:
            count+=1;depth+=1;inside=True;normalize(n,document['parameters'])
            structs+=k in STRUCTURES;seqs+=k in SEQUENCES
            if numeric and k in STRUCTURES+SEQUENCES:raise ValueError('structural/sequence results cannot feed numeric sources')
            if count>MAX_OPERATORS or structs>MAX_STRUCTURES or seqs>old.MAX_SEQUENCES or depth>MAX_DEPTH:raise ValueError('combined structural/temporal complexity limit')
        if inside and k in ('price_ref','period_ref','indicator_ref') and n.get('mode')!='closed':raise ValueError('closed structural observations required')
        for child in children(n):scan(child,depth,inside,numeric)
    for spec in document['nodes'].values():
        if spec['kind']=='numeric_source':scan(spec['expression'],numeric=True)
    scan(document['expression']);return count

def catalogue():return dict(version=VERSION,operators={k:FORMULAS[k] for k in STRUCTURES},
    limits=dict(side=MAX_SIDE,search=MAX_SEARCH,order=MAX_ORDER,structures=MAX_STRUCTURES,total_temporal=MAX_OPERATORS,combined_depth=MAX_DEPTH,combined_records=MAX_QUERIES,expansion=MAX_EXPANSION),
    compositions=['HigherHigh','HigherLow','LowerHigh','LowerLow','support/resistance references','Level(A,B,f)','Projection(Base,Distance,Multiplier)'])
