from copy import deepcopy
from dataclasses import FrozenInstanceError
from pathlib import Path
import zipfile
import pytest
from PIL import Image
from src.main.domain import Artifact, Process, SeparationTree, TreeConnection, VisualReference
from src.main.examples.engineering_examples import synthetic_tree, source_cable_tree
from src.main.services.tree_document_export import TreeDocumentExportService
from src.main.services.document_export_service import DocumentExportService
from src.main.loader_se.disassembly_loader import build_tree_report

def test_shared_snapshot_modes_order_and_in_memory():
    tree=synthetic_tree(); before=tree.to_dict()
    report=build_tree_report(tree,mode="pathway",pathway_id="synthetic-motor")
    assert report.process_ids==("motor","motor-split")
    assert "manual" not in report.process_ids
    assert {"motor-sheath","motor-inner","motor-copper","motor-pvc"}<=set(report.artifact_ids)
    assert report.calculations[0].cost.value==pytest.approx(.515)
    assert tree.to_dict()==before
    with pytest.raises(FrozenInstanceError): report.title="changed"
    complete=build_tree_report(tree,mode="tree")
    assert len(complete.process_ids)==4 and complete.calculations==()
    assert any("not one executable sequence" in p for s in complete.sections for p in s.paragraphs)
    comparison=build_tree_report(tree,mode="comparison",pathway_ids=[p.id for p in tree.pathways])
    assert len(comparison.calculations)==2

@pytest.mark.parametrize("fmt",["html","md","txt","docx","pptx"])
def test_all_formats_consistent(tmp_path,fmt):
    tree=synthetic_tree(); before=deepcopy(tree.to_dict())
    output=DocumentExportService().export(tree,tmp_path/("guide."+fmt),fmt,mode="pathway",pathway_id="synthetic-motor")
    path=Path(output); assert path.is_file() and path.stat().st_size>100
    if fmt in ("pptx","docx"):
        with zipfile.ZipFile(path) as archive:
            xml="".join(archive.read(k).decode("utf-8") for k in archive.namelist() if k.endswith(".xml"))
        assert "0.515" in xml
        assert "Synthetic motor stripping" in xml
        assert "Synthetic manual stripping" not in xml
    else:
        text=path.read_text(encoding="utf-8")
        assert "0.515" in text
        assert "Synthetic motor stripping" in text
        assert "Synthetic manual stripping" not in text
    assert tree.to_dict()==before

@pytest.mark.parametrize("fmt",["html","pptx","docx","md","txt"])
def test_all_modes_exports(tmp_path,fmt):
    tree=synthetic_tree()
    for mode in ("tree","comparison"):
        path=TreeDocumentExportService().export(tree,tmp_path/(mode+"."+fmt),fmt,mode=mode,pathway_ids=[p.id for p in tree.pathways])
        assert Path(path).stat().st_size>100

def test_incomplete_guide_blocked_but_tree_and_comparison_allowed(tmp_path):
    tree=synthetic_tree(); tree.pathways[0].choices={}
    destination=tmp_path/"existing.html"; destination.write_text("preserve")
    with pytest.raises(ValueError,match="blocked"):
        TreeDocumentExportService().export(tree,destination,"html",mode="pathway",pathway_id=tree.pathways[0].id)
    assert destination.read_text()=="preserve"
    report=build_tree_report(tree,mode="comparison",pathway_ids=[p.id for p in tree.pathways])
    assert report.warnings and not report.comparable
    draft=SeparationTree(artifacts=[Artifact(id="unconnected")],processes=[Process(id="orphan")])
    assert build_tree_report(draft,mode="tree").warnings

def test_input_images_instructions_missing_and_portability(tmp_path):
    tree=synthetic_tree()
    for key,color in (("root","red"),("motor-inner","blue"),("motor","green")):
        path=tmp_path/(key+".png"); Image.new("RGB",(20,20),color).save(path)
        tree.node(key).visuals=[VisualReference(path.name)]
    tree.node("motor").instructions[0].visuals=[VisualReference("root.png")]
    tree.node("motor").instructions[1].visuals=[VisualReference("absent.png")]
    report=build_tree_report(tree,mode="pathway",pathway_id="synthetic-motor",asset_root=tmp_path)
    processes=[s for s in report.sections if s.title.startswith("Process:")]
    assert processes[0].images[0].owner_id=="root"
    assert processes[1].images[0].owner_id=="motor-inner"
    instructions=[s for s in report.sections if s.title.startswith("Instruction")]
    assert "incision" in instructions[0].title and "removal" in instructions[1].title
    assert any("absent.png" in w for w in report.warnings)
    service=TreeDocumentExportService()
    for fmt in ("html","md","pptx","docx"):
        path=Path(service.write(report,tmp_path/("portable."+fmt),fmt))
        assert path.is_file()
        if fmt in ("pptx","docx"):
            with zipfile.ZipFile(path) as archive:
                assert len([n for n in archive.namelist() if "/media/" in n])>=2
    markdown=(tmp_path/"portable.md").read_text(encoding="utf-8")
    assert "portable-assets/" in markdown
    assert len(list((tmp_path/"portable-assets").iterdir()))>=2
    html=(tmp_path/"portable.html").read_text(encoding="utf-8")
    assert "data:image/png;base64" in html
    assert "data-grade=" in html and "data-mass=" in html

def test_multiple_continuing_outputs_order_uses_dependencies_not_coordinates():
    tree=synthetic_tree()
    tree.pathways[1].choices={}
    tree.connections=[e for e in tree.connections if e.source!="root" or e.target=="motor"]
    tree.processes=[p for p in tree.processes if not p.id.startswith("manual")]
    tree.artifacts=[a for a in tree.artifacts if not a.id.startswith("manual")]
    valid={a.id for a in tree.artifacts}|{p.id for p in tree.processes}
    tree.connections=[e for e in tree.connections if e.source in valid and e.target in valid]
    tree.pathways=tree.pathways[1:]
    # Add an independent AND branch that also continues.
    tree.artifacts.append(Artifact(id="extra",name="Continuing extra"))
    tree.artifacts.append(Artifact(id="extra-terminal",name="Extra result"))
    tree.processes.append(Process(id="aaa-sibling",name="Other continuing Process"))
    tree.connections.extend([TreeConnection("motor","extra"),TreeConnection("extra","aaa-sibling"),TreeConnection("aaa-sibling","extra-terminal")])
    report=build_tree_report(tree,mode="pathway",pathway_id=tree.pathways[0].id)
    assert report.process_ids==("motor","aaa-sibling","motor-split")
    assert "extra" in report.artifact_ids
    output=next(s for s in report.sections if s.title=="AND joint outputs")
    assert sum(row[3]=="Continuing Artifact" for row in output.tables[0].rows)==2

def test_source_unknowns_do_not_become_totals():
    report=build_tree_report(source_cable_tree(),mode="comparison",pathway_ids=("route-manual","route-shredding"))
    assert not report.comparable
    assert all(not a.cost.complete for a in report.calculations)


def test_explicit_sequence_order_and_unnamed_guide():
    from src.main.loader_se.disassembly_loader.linearizer import order_separation_processes
    tree=synthetic_tree()
    tree.node("motor").execution_order=-1
    assert order_separation_processes(tree)[0]=="motor"
    tree.node("root").name=""
    with pytest.raises(ValueError,match="require names"):
        build_tree_report(tree,mode="pathway",pathway_id="synthetic-motor")


def test_unsaved_managed_images_use_application_resolver(tmp_path):
    from unittest.mock import patch
    from src.main.utils.image_handler import ImageHandler
    handler=ImageHandler(str(tmp_path/"managed"))
    image=tmp_path/"upload.png"; Image.new("RGB",(25,25),"purple").save(image)
    reference=handler.upload_image(str(image),entity_type="component")
    tree=synthetic_tree(); tree.node("root").visuals=[VisualReference(reference)]
    tree.node("motor").instructions[0].visuals=[VisualReference(reference)]
    before=tree.to_dict()
    with patch("src.main.utils.image_handler.get_image_handler",return_value=handler):
        report=build_tree_report(tree,mode="pathway",pathway_id="synthetic-motor",asset_root=tmp_path/"unsaved")
    process=next(s for s in report.sections if s.title=="Process: Synthetic motor stripping")
    assert process.images and process.images[0].owner_id=="root"
    assert any(s.images for s in report.sections if s.title.startswith("Instruction"))
    assert not any(reference in warning for warning in report.warnings)
    assert tree.to_dict()==before

