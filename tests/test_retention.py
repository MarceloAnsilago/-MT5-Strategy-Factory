"""G.1 exact oracle comparisons and fail-closed lifecycle checks."""
import unittest
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch
import factory_integration_fixtures as f
import selection_fixtures as e
from strategy_factory import indicator_library_v8 as lib, retention_executor_v1 as run
from strategy_factory.retention_plan import lifecycle
from strategy_factory.research.selection_runtime import verify_bundle, replay_bundle


def compare(test, document, dataset, decision):
    env=lib.request(document,profile='composition_offline')
    a=lib.evaluate(env,dataset,decision,opt_in=True)
    b=run.evaluate(env,dataset,decision,opt_in=True)
    test.assertEqual((a.status,a.type,a.value),(b.status,b.type,b.value))
    test.assertEqual(str(a.value),str(b.value))
    for field in run.PROOF_FIELDS:
        test.assertEqual(getattr(a.snapshot,field),getattr(b.snapshot,field),field)
    test.assertTrue(verify_bundle(b.snapshot))
    test.assertTrue(replay_bundle(b.snapshot,dataset))
    test.assertTrue(run.replay_bundle(b.snapshot,dataset))
    return b


class Equivalence(unittest.TestCase):
    pass


def integrated(number):
    def test(self):
        i=f.case(number);compare(self,i['document'],i['dataset'],i['decision'])
    return test


for number in range(1,29):
    setattr(Equivalence,'test_integrated_%02d'%number,integrated(number))


def catalogue_case(name, buffer=None):
    def test(self):
        from integrated_fixtures import catalogue
        ds,at,meta,_=e.fixture(80,volume=True)
        doc=e.adopt(catalogue(ds.calendar,meta)[name])
        if buffer:doc['expression']=e.c.series('value',buffer)
        compare(self,doc,ds,at)
    return test


for name in ('SMA','EMA','DEMA','TEMA','BOLLINGER','DONCHIAN','ADX_GENERIC','SUPERTREND'):
    setattr(Equivalence,'test_catalogue_'+name,catalogue_case(name))
for buffer in ('main','signal','histogram'):
    setattr(Equivalence,'test_MACD_'+buffer,catalogue_case('MACD',buffer))


class Safety(unittest.TestCase):
    def item(self):
        i=f.case(13)
        return i,lib.request(i['document'],profile='composition_offline')

    def test_opt_in_required(self):
        i,env=self.item()
        with self.assertRaises(ValueError):run.evaluate(env,i['dataset'],i['decision'])

    def test_missing_dependency(self):
        i,env=self.item();g=lib.compile_graph(env);name=g.order[-1]
        g.nodes[name]=replace(g.nodes[name],dependencies=(('absent','main'),))
        with self.assertRaises(ValueError):lifecycle(g)

    def test_noncausal_dependency(self):
        i,env=self.item();g=lib.compile_graph(env);name=g.order[0]
        g.nodes[name]=replace(g.nodes[name],dependencies=((name,next(iter(g.nodes[name].buffers))),))
        with self.assertRaises(ValueError):lifecycle(g)

    def test_premature_release_detected(self):
        i,env=self.item();g=lib.compile_graph(env);plan=lifecycle(g)
        plan.pinned=frozenset()
        for row in plan.values():row['last_consumer']=-1
        with patch.object(run,'lifecycle',return_value=plan):
            with self.assertRaises(KeyError):run.evaluate(env,i['dataset'],i['decision'],opt_in=True)

    def test_replay_incomplete(self):
        i,env=self.item();b=run.evaluate(env,i['dataset'],i['decision'],opt_in=True)
        with self.assertRaises((ValueError,KeyError)):
            run.replay_bundle(replace(b.snapshot,buffers=()),i['dataset'])

    def test_budget_still_protects(self):
        i,env=self.item()
        with self.assertRaises(run.EvaluationLimitError):
            run.evaluate(env,i['dataset'],i['decision'],opt_in=True,max_work=1)

    def test_memory_still_protects(self):
        i,env=self.item()
        with patch.object(run,'MAX_VECTOR_CELLS',100):
            with self.assertRaises(run.EvaluationLimitError):
                run.evaluate(env,i['dataset'],i['decision'],opt_in=True)

    def test_replay_contract_required(self):
        i,env=self.item();b=lib.evaluate(env,i['dataset'],i['decision'],opt_in=True)
        with self.assertRaises(ValueError):run.replay_bundle(b.snapshot,i['dataset'])

    def test_gap_and_warmup(self):
        for drop,count in [((5,0),48),(None,2)]:
            ds,at,_,_=e.fixture(count,drop=drop)
            doc=e.document(ds.calendar,e.c.series('value'),e.indicator('EMA',3))
            result=compare(self,doc,ds,at)
            self.assertEqual(result.status,'unavailable')

    def test_shared_multiple_consumers(self):
        ds,at,_,_=e.fixture()
        nodes=e.indicator('DEMA',3)
        nodes['second']=deepcopy(nodes['value'])
        doc=e.document(ds.calendar,e.h.op('eq',e.c.series('value'),e.c.series('second')),nodes)
        result=compare(self,doc,ds,at)
        self.assertTrue(result.value)
        self.assertGreater(result.snapshot.reused_nodes,0)

    def test_ichimoku_2000_replay(self):
        from measure_factory_integration import performance_docs
        ds,at,meta,_=e.fixture(2000,volume=True)
        env=lib.request(performance_docs(ds,meta)['ichimoku_multiple_buffers'],profile='composition_offline')
        with self.assertRaises(run.EvaluationLimitError):lib.evaluate(env,ds,at,opt_in=True)
        b=run.evaluate(env,ds,at,opt_in=True)
        self.assertEqual(b.status,'available')
        self.assertLessEqual(b.snapshot.temporary_peak_entries,100000)
        self.assertEqual(b.snapshot.selection_metrics['scratch_peak_entries'],27986)
        self.assertTrue(run.replay_bundle(b.snapshot,ds))


if __name__=='__main__':unittest.main()
