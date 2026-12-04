"""sf-sequence-1 extends the closed temporal surface, without changing temporal-1."""
from . import temporal_contract as old
from ..composition_graph import children
from ..expressions import exact
VERSION='sf-sequence-1'
SEQUENCES=('consecutive_true','count_true','bars_since','all_true','any_true')
FORMULAS=dict(old.FORMULAS,consecutive_true='strict-all-observations-1',all_true='strict-all-observations-1',
    count_true='strict-true-observation-count-1',any_true='strict-any-observation-1',bars_since='strict-inclusive-most-recent-1')
OPERATORS=old.OPERATORS+SEQUENCES
CROSS=old.CROSS
SEQUENCE=old.SEQUENCE
MAX_OPERATORS=old.MAX_OPERATORS
MAX_DEPTH=old.MAX_DEPTH
MAX_OFFSET=old.MAX_OFFSET
MAX_TRANSITIONS=old.MAX_TRANSITIONS
MAX_QUERIES=old.MAX_QUERIES
MAX_EXPANSION=old.MAX_EXPANSION
MAX_SEQUENCES=12
MAX_WINDOW=64
parameters=old.parameters

def normalize(n,params):
    if n['kind'] not in SEQUENCES:return old.normalize(n,params)
    key='max_lookback' if n['kind']=='bars_since' else 'period'
    exact(n,{'kind','formula','instrument','timeframe','sampling','availability','arg',key})
    if n['formula']!=FORMULAS[n['kind']] or n['sampling']!='closed_expected' or n['availability']!='strict_full_window':
        raise ValueError('unknown sequence formula/sampling/availability')
    parameters.options(n[key],params,1,MAX_OFFSET if key=='max_lookback' else MAX_WINDOW)
    return n

def audit(document):
    count=seqs=0
    def scan(n,depth=0,inside=False,numeric=False):
        nonlocal count,seqs
        k=n.get('kind')
        if k in OPERATORS:
            count+=1;depth+=1;inside=True;normalize(n,document['parameters'])
            if k in SEQUENCES:
                seqs+=1
                if numeric:raise ValueError('sequence results cannot feed numeric sources')
            if count>MAX_OPERATORS or seqs>MAX_SEQUENCES or depth>MAX_DEPTH:raise ValueError('sequence/temporal count/depth limit')
        if inside and k in ('price_ref','period_ref','indicator_ref') and n.get('mode')!='closed':raise ValueError('closed sequence observations required')
        for child in children(n):scan(child,depth,inside,numeric)
    for spec in document['nodes'].values():
        if spec['kind']=='numeric_source':scan(spec['expression'],numeric=True)
    scan(document['expression']);return count

def catalogue():
    return dict(version=VERSION,temporal_base=old.VERSION,operators={k:dict(formula=FORMULAS[k],availability='strict_full_window',
        parameter='inclusive offset 1..255' if k=='bars_since' else 'observations 1..64',alias_of='all_true' if k=='consecutive_true' else None) for k in SEQUENCES},
        limits=dict(sequences=MAX_SEQUENCES,total_temporal=MAX_OPERATORS,combined_depth=MAX_DEPTH,window=MAX_WINDOW,max_lookback=MAX_OFFSET,unique_records=MAX_QUERIES,expansion=MAX_EXPANSION))
