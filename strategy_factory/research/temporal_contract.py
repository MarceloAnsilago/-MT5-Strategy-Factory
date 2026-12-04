"""Closed sf-temporal-1 AST contract; not an indicator registry or event engine."""
from .. import expressions as v1
from ..composition_graph import children
from . import recurrent_indicators as parameters

VERSION='sf-temporal-1'
FORMULAS=dict(cross_above='closed-cross-previous-le-current-gt-1',cross_below='closed-cross-previous-ge-current-lt-1',
    delta='closed-whole-expression-difference-1',roc_temporal='closed-positive-path-relative-percent-1',
    rising='closed-strict-rising-transitions-1',falling='closed-strict-falling-transitions-1',
    slope_endpoints='closed-endpoints-per-sampling-observation-1',changed='closed-whole-expression-not-equal-1',
    at_offset='closed-whole-expression-relative-offset-1')
OPERATORS=tuple(FORMULAS)
CROSS=('cross_above','cross_below')
SEQUENCE=('rising','falling','roc_temporal')
MAX_OPERATORS=16
MAX_DEPTH=3
MAX_OFFSET=255
MAX_TRANSITIONS=64
MAX_QUERIES=4096
MAX_EXPANSION=4096


def normalize(n,params):
    k=n['kind'];keys={'kind','formula','instrument','timeframe','sampling'}|({'args'} if k in CROSS else {'arg'})
    if k not in CROSS:keys.add('offset' if k=='at_offset' else 'period')
    if k=='roc_temporal':keys.add('domain')
    v1.exact(n,keys)
    if n['formula']!=FORMULAS[k] or n['sampling']!='closed_expected':raise ValueError('unknown temporal formula/sampling policy')
    if k in CROSS:
        if type(n['args']) is not list or len(n['args'])!=2:raise ValueError('cross requires two operands')
    else:
        key='offset' if k=='at_offset' else 'period';low=0 if k=='at_offset' else 1
        high=MAX_TRANSITIONS if k in SEQUENCE else MAX_OFFSET
        parameters.options(n[key],params,low,high)
    if k=='roc_temporal' and n['domain']!='strict_positive_path':raise ValueError('explicit strict positive ROC path required')
    return n


def audit(document):
    count=0
    def scan(n,depth=0,inside=False):
        nonlocal count
        k=n.get('kind');temporal=k in OPERATORS
        if temporal:
            count+=1;depth+=1;inside=True
            if count>MAX_OPERATORS or depth>MAX_DEPTH:raise ValueError('temporal count/depth limit')
            normalize(n,document['parameters'])
        if inside and k in ('price_ref','indicator_ref','period_ref') and n.get('mode')!='closed':raise ValueError('temporal operands require closed observations')
        for child in children(n):scan(child,depth,inside)
    for spec in document['nodes'].values():
        if spec['kind']=='numeric_source':scan(spec['expression'])
    scan(document['expression']);return count


def catalogue():
    return dict(version=VERSION,operators={k:dict(formula=f,sampling='closed_expected',
        semantics='whole expression at selected closed slot end',availability='strict expected path and all required operands',
        parameter='offset 0..255' if k=='at_offset' else 'two observations' if k in CROSS else 'transitions 1..64' if k in SEQUENCE else 'transitions 1..255') for k,f in FORMULAS.items()},
        limits=dict(operators=MAX_OPERATORS,depth=MAX_DEPTH,offset=MAX_OFFSET,sequence_transitions=MAX_TRANSITIONS,unique_queries=MAX_QUERIES,expansion=MAX_EXPANSION))
