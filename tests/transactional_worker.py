"""Real child processes: os._exit deliberately bypasses cleanup and SQLite close."""
import sys,time
from pathlib import Path
from strategy_factory import transactional_checkpoint_v1 as t
import test_order_validity as e

def main():
    directory,mode,fault=sys.argv[1:]
    kw=dict(experiment='test',profile=t.a.v.profiles.BALANCED,resources=t.LIMIT,opt_in=True)
    h=e.setup('limit')
    if mode=='recover':t.Session.open(directory,fault=fault,**kw);return
    s=t.Session.open(directory,**kw)
    if mode=='hold':
        original=t.trip
        def pause(selected,point):
            if point=='before_commit':
                Path(directory,'ready').write_text('ready',encoding='utf8')
                while not Path(directory,'release').exists():time.sleep(.02)
            original(selected,point)
        t.trip=pause
    operation=h.ops[0]
    if mode=='market':
        import test_market_simulation as f
        _,cmd,tape,src,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
        operation=(cmd,tape)
    s.apply(*operation,request_id='one',expected_checkpoint=s.checkpoint.root,fault=fault)
if __name__=='__main__':main()
