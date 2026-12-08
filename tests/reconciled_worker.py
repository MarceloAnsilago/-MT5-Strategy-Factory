"""Representative G crash points; the complete F.3 crash matrix is not repeated."""
import sys
from strategy_factory import reconciled_session_v1 as r
from test_reconciled_session import KW,market_case,routes_for
from test_account_reconciliation import account

path,point=sys.argv[1:];ac=account();src,cmd,tape,ins,want=market_case()
s=r.Session.open(path,account=ac,**KW)
s.apply(cmd,tape,request_id='fill',expected_checkpoint=s.checkpoint.root,routes=routes_for(ac,want),fault=point)
