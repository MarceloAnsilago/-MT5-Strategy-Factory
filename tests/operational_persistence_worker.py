"""Local subprocess crash probe. No financial terminals or external services."""
from pathlib import Path
import json,os,sys,time
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parent)]
import test_operational_transitions as f
from strategy_factory import operational_persistence_v1 as p


class FaultStore(p.Store):
    point=None
    def _checkpoint(self,point):
        if point==self.point:
            if len(sys.argv)>3 and sys.argv[3]=='pause':
                print('READY',flush=True)
                while True:time.sleep(.05)
            os._exit(86)


if __name__=='__main__':
    store=FaultStore(sys.argv[1],opt_in=True);req=f.f.cross();definition=f.definition(req);decision=f.decision(req);request_id='crash-request'
    if len(sys.argv)>4 and sys.argv[4]=='sequence':
        req,definition,sequence=f.TransitionsAcceptance().sequence();decision=sequence[0];request_id='first'
    point=sys.argv[2]
    if point in ('opening','restoring'):store.point=point
    live=store.restore(definition,req.consumer)
    store.point=point
    out=live.publish(decision,request_id,expected_head=live.head)
    print(json.dumps(dict(status=out.status,head=out.head)),flush=True)
