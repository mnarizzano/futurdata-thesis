"""Scientific and graph regressions for the source-complete reference case."""
from copy import deepcopy
from pathlib import Path
import hashlib,importlib.util,json,zipfile
import pytest
from src.main.domain import Artifact
from src.main.repositories.tree_project_repository import TreeProjectRepository,catalog_references
from src.main.services.tree_validation import validate_tree
from src.main.services.pathways import evaluate_pathway
from src.main.services.engineering.pathway import analyze_pathway,analyze_project,compare_pathways
from src.main.services.engineering import artifact_balance
from src.main.services.tree_document_export import TreeDocumentExportService
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("uc1_builder",ROOT/"scripts/build_complete_uc1.py")
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
@pytest.fixture
def case():return builder.build()[0]

def test_source_complete_topology(case):
    assert validate_tree(case,completed=True).valid
    assert (len(case.artifacts),len(case.processes),len(case.connections))==(73,34,106)
    assert sum(len(case.outgoing(a.id))>1 for a in case.artifacts)==10
    assert sum(len(case.outgoing(p.id))>1 for p in case.processes)==32
    assert sum(case.is_terminal(a.id) for a in case.artifacts)==60
    assert sum(len(p.instructions) for p in case.processes)==35
    ids=[n.id for n in (*case.artifacts,*case.processes)]
    assert len(set(ids))==107

def test_three_distinct_conductors_and_all_nested_options(case):
    for code in ('P0','P1','P2'):
        outputs=[case.node(k) for k in case.outgoing(code)]
        assert len(outputs)==4
        conductors=[a for a in outputs if a.artifact_type_id=='M2']
        assert len(conductors)==3
        assert {a.color.name for a in conductors}=={'Marrone','Blu','Giallo/Verde'}
        for a in conductors:
            assert len(case.outgoing(a.id))==3
            for pid in case.outgoing(a.id):
                assert {case.node(k).artifact_type_id for k in case.outgoing(pid)}=={'M3','M4'}

def test_industrial_distinct_fine_occurrence_and_unknown_iron(case):
    assert case.incoming('P5')==['M6']
    assert case.incoming('P6')==['M6--P5']
    assert case.node('M6--P5').artifact_type_id=='M6'
    assert case.node('M5').mass.value is None
    assert case.node('M7').mass.value is None
    assert case.node('M5').materials[-1].mass.value is None

def test_source_conflicts_preserved(case):
    assert case.node('M0').mass.value==83
    outputs=[case.node(k).mass.value for k in case.outgoing('P0')]
    assert sum(outputs)==81
    a=case.node('M2--P0--C1')
    assert a.extensions['source_record']['reported_percentages']['Rame']==40
    assert {m.name:m.mass.value for m in a.materials}=={'Rame':9.6,'PVC':6.4}
    a=case.node('M8')
    assert a.mass.value==33 and sum(m.mass.value for m in a.materials)==35
    assert artifact_balance(a).balance.status=="Mass discrepancy"
    assert case.node('M9').materials[-1].mass.origin.value=='calculated'

def test_no_unjustified_inner_rates_or_synthetic_operations(case):
    inner=[p for p in case.processes if '--M2--' in p.id]
    assert len(inner)==27
    assert all(not p.instructions and not p.productivity and not p.costs and not p.resources for p in inner)
    assert all(p.mass_losses is None for p in case.processes)
    assert all(not p.environment.emissions for p in case.processes)
    assert not any('illustrative' in p.id or 'synthetic' in p.id for p in case.processes)

def test_named_paths_and_no_intermediate_double_count(case):
    assert len(case.pathways)==5
    for p in case.pathways:
        result=evaluate_pathway(case,p)
        assert result.complete
        assert len(result.process_ids)==4
        assert len(result.terminal_ids)==(3 if p.id=='route-industrial' else 7)
        assert not any(case.outgoing(k) for k in result.terminal_ids)
        analysis=analyze_pathway(case,p)
        assert not analysis.complete
        assert not analysis.losses.complete

def test_actual_input_mass_and_no_cost_double_count(case):
    result=analyze_pathway(case,case.pathways[0])
    initial=next(p for p in result.processes if p.process_id=='P0')
    assert initial.time.processing.value==pytest.approx(49.8)
    assert initial.cost.total.value==pytest.approx(83/1e6*4365)
    industrial=analyze_pathway(case,case.pathways[-1])
    values={p.process_id:p for p in industrial.processes}
    assert values['P4'].time.processing.value is None
    assert values['P5'].input_id=='M6'
    assert values['P6'].input_id=='M6--P5'
    assert values['P5'].cost.total.value==pytest.approx(83/1e6*17)

def test_catalogs_and_source_coverage(case):
    for kind,ref in catalog_references(case):
        if ref.catalog_id is not None:assert any(row['id']==ref.catalog_id for row in case.catalogs[kind])
    assert case.provenance['source_pages']==list(range(1,18))
    assert all(n.extensions['source_pages'] for n in (*case.artifacts,*case.processes))
    assert all(a.mass.status.value in ('assumed','unknown') for a in case.artifacts)

def test_json_zip_portability_and_no_mutation(case,tmp_path):
    before=deepcopy(case.to_dict());repo=TreeProjectRepository()
    for suffix in ('json','ariadne.zip'):
        path=tmp_path/f'project.{suffix}'
        repo.save(case,path,asset_root=builder.OUT)
        loaded=repo.load(path)
        assert validate_tree(loaded.tree,completed=True).valid
        assert len(loaded.tree.connections)==106
        assert all((Path(loaded.asset_root)/v.path).exists() for p in loaded.tree.processes for v in p.visuals)
    assert case.to_dict()==before

@pytest.mark.parametrize('mode',['tree','pathway','comparison'])
def test_export_preparation_is_shared_and_nonmutating(case,mode):
    before=deepcopy(case.to_dict());kwargs={'mode':mode,'asset_root':builder.OUT}
    if mode=='pathway':kwargs['pathway_id']='route-P0'
    if mode=='comparison':kwargs['pathway_ids']=[p.id for p in case.pathways]
    report=TreeDocumentExportService().prepare(case,**kwargs)
    if mode=='pathway':assert len(report.process_ids)==4 and 'P1' not in report.process_ids
    assert report.guide
    assert case.to_dict()==before

def test_old_examples_unchanged():
    records=json.loads((ROOT/'docs/uc1-complete/preserved-inputs.json').read_text(encoding='utf-8'))
    for path,digest in records.items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest


def test_generated_delivery_formats_and_portable_markdown_assets():
    import re
    stems=['complete-tree','route-P0','route-P1','route-P2','route-mixed','route-industrial','engineering-comparison']
    for stem in stems:
        for fmt in ('html','pptx','docx','md','txt'):
            path=builder.OUT/'exports'/f'{stem}.{fmt}'
            assert path.is_file() and path.stat().st_size>100
            if fmt in ('pptx','docx'):
                with zipfile.ZipFile(path) as archive:assert archive.testzip() is None
            else:
                text=path.read_text(encoding='utf-8')
                assert '\ufffd' not in text
                if fmt=='md':
                    for asset in re.findall(r'!\[[^\]]*\]\(([^)]+)\)',text):
                        assert (path.parent/asset).is_file(),asset


def test_ferrous_recovery_remains_unknown(case):
    assert case.node('M7').recovery_classification is None
    result=analyze_pathway(case,case.pathways[-1])
    assert all(not material.recovered.complete for material in result.recovery.materials)
    assert all(material.recovered.value is None for material in result.recovery.materials)
