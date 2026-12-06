"""Document-only closure audit; collect all IDs, run only affected integrity guards."""
from pathlib import Path
import hashlib,io,json,re,subprocess,sys,tarfile,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
from historical_document_boundary import DOCUMENT,REVISION,SHA256_LF,exclude_authorized_document

BASE='2842c7c6e760d5b83744f543af14a50543fd46c2'
ROADMAP='docs/SF_SUCCESSOR_PLAN.md'
APPEND_SHA='b1e50472cc08bf5174492be1187b339298a814bfef3ea9cdcdb277a937a2ee00'
OUTPUT=ROOT/'docs/SF_O12_7_CLOSURE_INTEGRITY.json'
NEW_DOCS=(
    'docs/SF_O12_7_CLOSURE_AUTHORIZATION.md','docs/SF_O12_7_CLOSURE.md',
    'docs/research/DEVELOPMENT_TRACKER.md','docs/SF_O12_8_SUBSTAGES_PROPOSAL.md',
    'docs/SF_O12_RETOMADA_AFTER_O12_7.md',
)
TARGETS=(
    'test_selections.SelectionAcceptance.test_CF_frozen_contracts',
    'test_factory_integration.EvidenceDiagnostics.test_no_native_runtime_changes',
    'test_factory_integration.IntegratedCausality.test_test_correction_only_one_method',
    'test_factory_integration.EvidenceDiagnostics.test_historical_and_roadmap_prefix',
    'test_selections.SelectionAcceptance.test_CI_setup019_preserved',
    'test_selections.SelectionAcceptance.test_CG_baseline_manifest',
    'test_historical_document_boundary',
)


def sha(raw):return hashlib.sha256(raw).hexdigest()
def normalized(raw):return raw.replace(b'\r\n',b'\n')
def sha_lf(raw):return sha(normalized(raw))
def read_json(path):return json.loads((ROOT/path).read_text(encoding='utf8'))


def frozen_base():
    names=subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],cwd=ROOT,text=True).splitlines()
    frozen={};roadmap=None
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT))) as tar:
        for member in tar:
            if not member.isfile():continue
            name=member.name;old=normalized(tar.extractfile(member).read());raw=(ROOT/name).read_bytes();current=normalized(raw)
            if name==ROADMAP:
                assert current.startswith(old) and current!=old
                suffix=current[len(old):];assert sha(suffix)==APPEND_SHA,'unauthorized roadmap suffix'
                roadmap=dict(path=name,base_commit=BASE,before_sha256_lf=sha(old),after_sha256_lf=sha(current),
                             unchanged_prefix=True,authorized_append_sha256_lf=sha(suffix),append_bytes_lf=len(suffix))
            else:
                assert old==current,name;frozen[name]=sha(current)
    assert set(frozen)|{ROADMAP}==set(names) and len(names)==652
    return frozen,roadmap


def collect_ids(baseline):
    ids=[];counts={}
    def visit(suite):
        if isinstance(suite,unittest.TestSuite):
            for child in suite:visit(child)
        else:ids.append(suite.id())
    for pattern in baseline['suites']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();visit(found)
    assert len(ids)==len(set(ids))==1502
    assert set(ids)==set(baseline['test_ids']) and counts==baseline['suites']
    return dict(count=len(ids),ids_sha256=sha(json.dumps(sorted(ids),separators=(',',':')).encode()),
                suite_counts=counts,missing_ids=[],additional_ids=[],collection_only=True,full_suite_reexecuted=False)


def slug(heading):
    heading=re.sub(r'[`*_]','',heading.strip().lower())
    return ''.join(c for c in heading if c.isalnum() or c in ' -_').replace(' ','-')


def check_links(text,path):
    checked=[]
    for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)',text):
        assert not re.match(r'\w+://',target),('unexpected external link',target)
        destination,_,anchor=target.partition('#');resolved=(path.parent/destination).resolve() if destination else path
        assert resolved.is_relative_to(ROOT)
        assert resolved.is_file() or resolved==OUTPUT,(path,target)
        if anchor:
            headings=[slug(line.lstrip('#')) for line in resolved.read_text(encoding='utf8').splitlines() if line.startswith('#')]
            assert anchor in headings,('missing anchor',path,target,headings)
        checked.append(dict(source=path.relative_to(ROOT).as_posix(),target=target))
    return checked


def document_checks(roadmap):
    hashes={};links=[]
    for name in NEW_DOCS+(ROADMAP,'tests/validate_o12_7_closure.py'):
        path=ROOT/name;raw=path.read_bytes();text=raw.decode('utf8',errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in text,name
        hashes[name]=sha_lf(raw)
        if path.suffix=='.md':
            body=normalized(raw)[-roadmap['append_bytes_lf']:].decode('utf8') if name==ROADMAP else text
            assert '?' not in body,('unexpected encoding/substitution marker',name)
            links+=check_links(body,path)
    closure=(ROOT/NEW_DOCS[1]).read_text(encoding='utf8')
    required=('SQLite local','um produtor por predicado matemático','Uma transição por decisão',
              'PETR4 como único ativo de admissão real','multiativo não homologado',
              'replay semântico integral','corte de energia','checkpoint operacional semântico incremental',
              'âncora externa confiável contra rollback coordenado','O12.8 não iniciada e não autorizada')
    for term in required:assert term in closure,term
    for name in ('docs/research/DEVELOPMENT_TRACKER.md','docs/SF_O12_8_SUBSTAGES_PROPOSAL.md','docs/SF_O12_RETOMADA_AFTER_O12_7.md'):
        text=(ROOT/name).read_text(encoding='utf8')
        assert 'não iniciada e não autorizada' in text.lower()
    return hashes,links


def main():
    baseline=read_json('docs/SF_O12_7D_VALIDATION.json')
    assert baseline['passed'] and baseline['distinct_tests']==1502
    assert not baseline['failures'] and not baseline['errors'] and not baseline['skipped']
    frozen,roadmap=frozen_base();ids=collect_ids(baseline);hashes,links=document_checks(roadmap)
    history_before=history_integrity();assert lib.registry()['counts']==dict(public=53,private=30)
    exclude_authorized_document([DOCUMENT])
    old=read_json('docs/SF_O12_7A_BASELINE_DIAGNOSTIC.json')
    for name,digest in old['logs'].items():assert sha((ROOT/name).read_bytes())==digest
    regularized=read_json('docs/SF_O12_7A_TEST_REGULARIZATION_VALIDATION.json')
    assert regularized['passed'] and regularized['distinct_tests']==1374
    # Run only the two historical guards, their dependent integrity checks and five adversarial cases.
    loader=unittest.TestLoader();suite=unittest.TestSuite(loader.loadTestsFromName(name) for name in TARGETS)
    assert suite.countTestCases()==11
    log_path=ROOT/'artifacts/SF_O12_7_CLOSURE_INTEGRITY_TESTS.log'
    with log_path.open('w',encoding='utf8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    assert result.wasSuccessful() and not result.skipped,log_path
    assert frozen_base()==(frozen,roadmap) and history_integrity()==history_before==201
    assert document_checks(roadmap)==(hashes,links)
    stages=[]
    for commit,count,file in (
        ('095b8fe',1369,'docs/SF_O12_7A_VALIDATION.json'),
        ('e20ca21',1374,'docs/SF_O12_7A_TEST_REGULARIZATION_VALIDATION.json'),
        ('43b1b34',1414,'docs/SF_O12_7B_VALIDATION.json'),
        ('8780b98',1462,'docs/SF_O12_7C_VALIDATION.json'),
        ('2842c7c',1502,'docs/SF_O12_7D_VALIDATION.json')):
        value=read_json(file);assert value['distinct_tests']==count
        full=subprocess.check_output(['git','rev-parse',commit],cwd=ROOT,text=True).strip()
        stages.append(dict(commit=full,validation=file,distinct_tests=count,passed=value['passed'],sha256_lf=sha_lf((ROOT/file).read_bytes()),reexecuted=False))
    output=dict(version='sf-o12-7-formal-documentary-closure-integrity-1',date='2026-12-06',timezone='America/Sao_Paulo',
        approved_technical_base=BASE,formal_closure_approved=True,experimental_offline_only=True,
        authorization='docs/SF_O12_7_CLOSURE_AUTHORIZATION.md',stages=stages,
        prior_validation=dict(path='docs/SF_O12_7D_VALIDATION.json',sha256_lf=sha_lf((ROOT/'docs/SF_O12_7D_VALIDATION.json').read_bytes()),
                              approved_tests=1502,failures=0,errors=0,skips=0,reexecuted=False),
        preserved_test_ids=ids,historical_files_preserved=201,registry_counts=lib.registry()['counts'],
        base_files_verified=652,frozen_base_files=651,frozen_base_files_sha256_lf=frozen,authorized_roadmap_append=roadmap,
        historical_boundary=dict(revision=REVISION,path=DOCUMENT,sha256_lf=SHA256_LF,helper_and_tests_unchanged=True,
            generic_future_permission_added=False,current_tracker='docs/research/DEVELOPMENT_TRACKER.md',original_failure_logs=old['logs']),
        affected_integrity_tests=dict(passed=True,count=11,failures=0,errors=0,skips=0,targets=list(TARGETS),
                                      log_sha256=sha(log_path.read_bytes())),
        strict_utf8=True,source_sha256_lf=hashes,document_links_checked=links,
        restrictions=dict(functional_changes=False,full_suite_reexecuted=False,benchmarks_repeated=False,
            formulas_runtimes_quotas_cas_changed=False,subagents=0,native_compilations=0,backtests=0,merge=False,
            orders_or_positions_implemented=False,mt5_rico_started=False,o12_8_started=False,o12_8_authorized=False),
        delivery_evaluation_pending=True)
    OUTPUT.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    raw=OUTPUT.read_bytes();assert '\ufffd' not in raw.decode('utf8',errors='strict') and not raw.startswith(b'\xef\xbb\xbf')
    print(json.dumps(dict(formal_closure=True,preserved_ids=1502,affected_integrity_tests=11,historical=201,
                         registry=output['registry_counts'],links=len(links),utf8=True,o12_8_started=False,o12_8_authorized=False)))


if __name__=='__main__':main()
