"""Single final regression for the explicitly authorized historical test repair."""
from pathlib import Path
import ast,hashlib,json,subprocess,sys,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
from historical_document_boundary import DOCUMENT,REVISION,SHA256_LF,exclude_authorized_document
BASE='095b8fe705e7f67ad458e22724039a1e8628a68d'
PREFIX='SF_O12_7A_TEST_REGULARIZATION'
ALLOWED={
    'tests/test_selections.py':{'test_CF_frozen_contracts'},
    'tests/test_factory_integration.py':{'test_no_native_runtime_changes','test_test_correction_only_one_method'},
}


def digest(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()


def audit():
    unchanged=0;modified={}
    for name in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines():
        old=subprocess.check_output(['git','show',BASE+':'+name]).replace(b'\r\n',b'\n')
        current=(ROOT/name).read_bytes().replace(b'\r\n',b'\n')
        if name not in ALLOWED:
            assert current==old,name;unchanged+=1;continue
        before=ast.parse(old);after=ast.parse(current);edits={}
        for tree in (before,after):
            for cls in tree.body:
                if isinstance(cls,ast.ClassDef):
                    for method in cls.body:
                        if isinstance(method,ast.FunctionDef) and method.name in ALLOWED[name]:
                            if tree is after:edits[method.name]=digest(ast.dump(method).encode())
                            method.body=[ast.Pass()]
        assert set(edits)==ALLOWED[name],name
        assert ast.dump(before)==ast.dump(after),name
        modified[name]=dict(before_sha256_lf=digest(old),after_sha256_lf=digest(current),methods=edits)
    exclude_authorized_document([DOCUMENT])
    closure_paths=subprocess.check_output(['git','diff',REVISION+'^',REVISION,'--name-only'],text=True).splitlines()
    assert set(closure_paths)=={'.gitignore','docs/SF_SUCCESSOR_PLAN.md',DOCUMENT,
        'docs/SF_O12_6_CLOSURE.md','docs/SF_O12_6_CLOSURE_INTEGRITY.json','docs/SF_O12_RETOMADA_2026_12_06.md'}
    paths=[ROOT/p for p in ALLOWED]+[ROOT/'tests/historical_document_boundary.py',
        ROOT/'tests/test_historical_document_boundary.py',Path(__file__).resolve()]
    paths+=list((ROOT/'docs').glob(PREFIX+'*'))
    encoding={}
    for path in paths:
        if path.name==PREFIX+'_VALIDATION.json':continue
        raw=path.read_bytes();text=raw.decode('utf8',errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in text,path
        encoding[str(path.relative_to(ROOT)).replace('\\','/')]=digest(raw)
    return dict(base=BASE,unchanged_base_files=unchanged,modified_base_files=modified,
        authorized_document=dict(commit=REVISION,path=DOCUMENT,sha256_lf=SHA256_LF),
        closure_paths=closure_paths,utf8_strict=True,source_sha256_lf=encoding)


def main():
    initial=audit();baseline=json.loads((ROOT/'docs/SF_O12_7A_VALIDATION.json').read_text(encoding='utf8'))
    suite=unittest.TestSuite();ids=[];counts={}
    def collect(s):
        if isinstance(s,unittest.TestSuite):
            for child in s:collect(child)
        else:ids.append(s.id())
    for pattern in list(baseline['suites'])+['test_historical_document_boundary.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();collect(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and len(baseline['test_ids'])==1369
    assert set(baseline['test_ids']).issubset(ids)
    before=history_integrity();started=time.perf_counter();log_path=ROOT/'artifacts'/(PREFIX+'_FINAL_TESTS.log')
    with log_path.open('w',encoding='utf8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=1).run(suite)
    elapsed=time.perf_counter()-started;assert audit()==initial
    after=history_integrity();assert before==after==201
    assert lib.registry()['counts']==dict(public=53,private=30)
    passed=result.wasSuccessful() and not result.skipped
    report_text=f'''# SF-O12.7A — regularização dos testes históricos

Base `095b8fe`, branch `sf-o12-offline`. Autorização preservada em
[{PREFIX}_AUTHORIZATION.md]({PREFIX}_AUTHORIZATION.md).

As duas falhas eram fronteiras documentais desatualizadas: comparações contra
`fe26305` e `3f662dc` acusavam o acréscimo autorizado de `RESEARCH_STATUS.md` em
`e026a1e`. A aprovação consta do encerramento formal e seu manifesto de integridade.
Esse commit mudou somente seis arquivos documentais/de controle, sem runtimes ou contratos.

A exceção agora exige o commit completo `{REVISION}` e SHA-256 LF `{SHA256_LF}`.
Somente esse conteúdo exato é excluído da lista de mudanças; as assertions e listas
originais de proteção continuam ativas. Não há permissão para revisão futura.

Arquivos existentes alterados: `tests/test_selections.py` (apenas CF) e
`tests/test_factory_integration.py` (guarda de runtime e guarda AST dependente).
Esta última precisa reconhecer a correção CF, além da exceção histórica CJ já
aprovada; exige também hash exato do arquivo de testes corrigido. Nenhum ID mudou.
Arquivos novos: helper `tests/historical_document_boundary.py`, cinco testes negativos/positivos,
validador dedicado e esta documentação/autorização/validação. Nenhuma implementação funcional mudou.

Direcionados: 11/11 aprovados. Os negativos demonstram rejeição de acréscimo não
autorizado no documento por ambos os testes originais, exclusão do documento,
alteração de outro documento/runtime e futura alteração no arquivo de testes.
As mutações são injetadas nas leituras, sem adulterar o workspace real.

Consolidado final único: **{result.testsRun}/{len(ids)} aprovados: {passed}**;
falhas {len(result.failures)}, erros {len(result.errors)}, skips {len(result.skipped)}.
Todos os 1.369 IDs anteriores preservados, mais {counts['test_historical_document_boundary.py']} novos.
Evidência detalhada em [{PREFIX}_VALIDATION.json]({PREFIX}_VALIDATION.json).
Comando: `python tests/validate_historical_document_boundary.py`.

Preservados 201 históricos, catálogo 53/30 e {initial['unchanged_base_files']} arquivos da base;
as únicas exceções são os dois arquivos de testes e seus três métodos delimitados.
Validação UTF-8 estrita, sem BOM/caractere de substituição. Relatórios, validação,
diagnóstico e logs originais das falhas continuam preservados, sem reescrita.

O12.7A foi aprovada funcionalmente pelo responsável; a regularização é entregue
para avaliação humana. Permanecem consumo em memória e sem garantia após reinício,
PETR4 como único ativo de admissão real, multiativo não homologado, ausência de
adaptador operacional para runtimes experimentais, limites de escala O12.6 e
ausência de autenticação de origem de mercado. Não houve benchmark, alteração de
fórmula/runtime/cota/CAS, subagente, MT5/Rico, compilação, backtest ou merge.
O12.7B/C/D não iniciadas.
'''
    (ROOT/'docs'/(PREFIX+'_REPORT.md')).write_text(report_text,encoding='utf8')
    final=audit()
    report=dict(version='sf-historical-document-regularization-1',date='2026-12-06',base=BASE,
        passed=passed,distinct_tests=len(ids),passed_tests=result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),
        previous_tests=1369,new_tests=counts['test_historical_document_boundary.py'],test_ids=sorted(ids),suites=counts,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=[t.id() for t,_ in result.skipped],
        elapsed_seconds=elapsed,historical_before_after=[before,after],registry_counts=lib.registry()['counts'],
        integrity=final,original_failure_evidence_preserved=True,human_evaluation_pending=True,
        final_log_sha256=hashlib.sha256(log_path.read_bytes()).hexdigest())
    (ROOT/'docs'/(PREFIX+'_VALIDATION.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','failures','errors','skipped','historical_before_after','registry_counts')}))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
