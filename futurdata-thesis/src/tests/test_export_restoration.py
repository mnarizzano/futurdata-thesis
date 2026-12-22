"""Presentation continuity and scientific invariants across restored export formats."""
from pathlib import Path
from dataclasses import FrozenInstanceError
import zipfile
import re
import pytest
from PIL import Image
from docx import Document
from pptx import Presentation
from src.main.examples.engineering_examples import synthetic_tree, source_cable_tree
from src.main.domain import VisualReference
from src.main.services.tree_document_export import TreeDocumentExportService
from src.main.services.procedure_export_options import GuideOptions

@pytest.fixture
def service():
    return TreeDocumentExportService()

def test_shared_prepared_procedures_and_supplementary_data(service):
    tree=synthetic_tree();before=tree.to_dict()
    report=service.prepare(tree,mode="pathway",pathway_id="synthetic-motor")
    guide=report.guide
    assert guide.procedures[0].input.id=="root"
    assert guide.procedures[1].input.id=="motor-inner"
    assert {a.id for a in guide.procedures[0].outputs}=={"motor-sheath","motor-inner"}
    assert tuple(i.id for i in guide.procedures[0].instructions)==("motor-i1","motor-i2")
    with pytest.raises(FrozenInstanceError):guide.title="changed"
    assert tree.to_dict()==before

def test_html_restores_historical_dark_wizard(service,tmp_path):
    report=service.prepare(source_cable_tree(),mode="pathway",pathway_id="route-motorized")
    path=Path(service.write(report,tmp_path/"guide.html","html"))
    text=path.read_text(encoding="utf-8")
    for marker in ("--bg:#0d1015","--accent:#d58a34","welcomeView","stepsList","progressBar","instruction-num",
                   "outputsList","summaryRows","imageModal","downloadReport","data-grade","data-mass","engineeringPanel"):
        assert marker in text
    assert "Start separation" in text
    assert "instructions [1] / duration / value" not in text
    assert "class='table-scroll'" not in text
    assert "raw properties" not in text
    assert "Manual stripping" not in text
    assert "Motorized stripping" in text

def test_complete_tree_is_unconfigured_decision_program_not_a_sequence(service):
    tree=source_cable_tree()
    report=service.prepare(tree,mode="tree",pathway_id="route-motorized")
    assert report.guide.selected_choices==()
    assert len(report.guide.branches[0].alternatives)==4
    assert report.calculations==()
    assert "not one executable sequence" in report.guide.scope_note

@pytest.mark.parametrize("fmt",["html","pptx","docx","md","txt"])
def test_engineering_exclusion_keeps_procedures_and_safety(service,tmp_path,fmt):
    tree=synthetic_tree();tree.node("motor").safety.preconditions=["EXPLICIT SAFETY CONDITION"]
    p=Path(service.export(tree,tmp_path/("guide."+fmt),fmt,mode="pathway",pathway_id="synthetic-motor",
                          options=GuideOptions(include_engineering=False)))
    if fmt in ("pptx","docx"):
        with zipfile.ZipFile(p) as z:
            text="".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".xml"))
    else:text=p.read_text(encoding="utf-8")
    assert "EXPLICIT SAFETY CONDITION" in text
    assert "Synthetic motor stripping" in text
    assert "0.515" not in text
    assert "instructions [1]" not in text

@pytest.mark.parametrize("fmt",["html","pptx","docx","md"])
def test_images_option_excludes_bytes_and_preserves_input_name(service,tmp_path,fmt):
    tree=synthetic_tree()
    image=tmp_path/"real.png";Image.new("RGB",(300,110),"navy").save(image)
    tree.node("root").visuals=[VisualReference(str(image))]
    tree.node("motor").instructions[0].visuals=[VisualReference(str(image))]
    path=Path(service.export(tree,tmp_path/("no-images."+fmt),fmt,mode="pathway",pathway_id="synthetic-motor",
                             options=GuideOptions(include_images=False)))
    if fmt in ("pptx","docx"):
        with zipfile.ZipFile(path) as z:
            assert not [n for n in z.namelist() if "/media/" in n]
            text="".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".xml"))
    else:
        text=path.read_text(encoding="utf-8")
        assert "data:image/png;base64" not in text
    assert "Synthetic 1 kg cable" in text

def test_pptx_dimensions_brand_colors_font_and_shape_bounds(service,tmp_path):
    path=service.export(synthetic_tree(),tmp_path/"deck.pptx","pptx",mode="pathway",pathway_id="synthetic-motor")
    deck=Presentation(path)
    assert round(deck.slide_width/914400,3)==13.333
    assert deck.slide_height==914400*7.5
    assert str(deck.slides[0].background.fill.fore_color.rgb)=="132238"
    assert "FUTURDATA THESIS" in "\n".join(s.text for s in deck.slides[0].shapes if s.has_text_frame)
    for slide in deck.slides:
        for shape in slide.shapes:
            assert shape.left>=0 and shape.top>=0
            assert shape.left+shape.width<=deck.slide_width+9144
            assert shape.top+shape.height<=deck.slide_height+9144
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    for run in p.runs:
                        assert run.font.name=="Arial"

def test_docx_preserves_native_word_page_setup_and_human_organization(service,tmp_path):
    path=service.export(synthetic_tree(),tmp_path/"guide.docx","docx",mode="pathway",pathway_id="synthetic-motor")
    document=Document(path);baseline=Document()
    assert document.sections[0].page_width==baseline.sections[0].page_width
    assert document.sections[0].page_height==baseline.sections[0].page_height
    assert document.sections[0].left_margin==baseline.sections[0].left_margin
    assert not document.tables
    text="\n".join(p.text for p in document.paragraphs)
    assert "Process 1: Synthetic motor stripping" in text
    assert "1. Synthetic incision" in text
    assert "2. Synthetic removal" in text
    assert "AND — jointly produced output Artifacts" in text
    assert "extensions /" not in text

def test_markdown_pagination_images_and_original_hierarchy(service,tmp_path):
    tree=synthetic_tree()
    path=Path(service.export(tree,tmp_path/"guide.md","md",mode="pathway",pathway_id="synthetic-motor",
                             options=GuideOptions(processes_per_page=1)))
    first=path.read_text(encoding="utf-8");second=(tmp_path/"guide-2.md").read_text(encoding="utf-8")
    assert "# Separation Guide" in first
    assert "## Contents" in first and "1. Synthetic incision" in first
    assert "Next page" in first and "Previous page" in second
    assert "guide-2.md#process-2" in first
    assert "## Starting Artifact" not in second
    assert "Terminal Artifact summary" not in first
    assert "Terminal Artifact summary" in second

def test_txt_restores_separators_indentation_and_avoids_raw_paths(service,tmp_path):
    path=Path(service.export(synthetic_tree(),tmp_path/"guide.txt","txt",mode="pathway",pathway_id="synthetic-motor"))
    text=path.read_text(encoding="utf-8")
    assert "="*70 in text and "-"*70 in text
    assert "  1. Synthetic incision" in text
    assert "  2. Synthetic removal" in text
    assert "AND — jointly produced output Artifacts" in text
    assert not re.search(r"instructions \[\d+\].*/.*value",text)

def test_long_instruction_uses_continuations_not_small_or_overflowing_text(service,tmp_path):
    tree=synthetic_tree()
    tree.node("motor").instructions[0].text=("Long recorded instruction text with all details retained. "*65).strip()
    path=service.export(tree,tmp_path/"long.pptx","pptx",mode="pathway",pathway_id="synthetic-motor",
                        options=GuideOptions(include_engineering=False))
    deck=Presentation(path)
    continuation=[s for s in deck.slides if any("— continued" in sh.text for sh in s.shapes if sh.has_text_frame)]
    assert len(continuation)>=4
    for slide in deck.slides:
        for shape in slide.shapes:
            if shape.has_text_frame and "Long recorded instruction" in shape.text:
                assert min(r.font.size.pt for p in shape.text_frame.paragraphs for r in p.runs)>=12


def test_original_pptx_front_matter_inventory_grouped_cards_and_closing(service,tmp_path):
    path=service.export(synthetic_tree(),tmp_path/"historical.pptx","pptx",mode="pathway",pathway_id="synthetic-motor",
                        options=GuideOptions(groups_per_slide=2,bom_rows_per_slide=5))
    deck=Presentation(path)
    text="\n".join(shape.text for slide in deck.slides for shape in slide.shapes if shape.has_text_frame)
    assert "Export scope and model summary" in text
    assert "Tools and safety notices" in text
    assert "EXPORT COMPLETE" in text
    assert "Processes 1–2" in text
    tables=[shape.table for slide in deck.slides for shape in slide.shapes if shape.has_table]
    assert tables and "Artifact" in [cell.text for cell in tables[0].rows[0].cells]
    assert any("EXPORT COMPLETE" in shape.text for shape in deck.slides[-1].shapes if shape.has_text_frame)

@pytest.mark.parametrize("fmt",["pptx","docx","md","txt"])
def test_range_options_are_explicit_excerpts_and_do_not_mutate_source(service,tmp_path,fmt):
    tree=synthetic_tree();before=tree.to_dict()
    path=service.export(tree,tmp_path/("excerpt."+fmt),fmt,mode="pathway",pathway_id="synthetic-motor",
                        options=GuideOptions(start_process=2,end_process=2))
    if fmt in ("pptx","docx"):
        with zipfile.ZipFile(path) as archive:
            text="".join(archive.read(n).decode("utf-8") for n in archive.namelist() if n.endswith(".xml"))
    else:text=Path(path).read_text(encoding="utf-8")
    assert "Excerpt only" in text
    assert "Synthetic inner separation" in text
    assert tree.to_dict()==before

def test_long_wide_name_retains_full_wording_on_readable_continuation_slides(service,tmp_path):
    tree=synthetic_tree()
    name="Recorded "+"W"*600+" final marker"
    tree.node("motor").name=name
    path=service.export(tree,tmp_path/"long-name.pptx","pptx",mode="pathway",pathway_id="synthetic-motor",
                        options=GuideOptions(include_engineering=False))
    deck=Presentation(path)
    content="".join(shape.text for slide in deck.slides for shape in slide.shapes if shape.has_text_frame)
    assert "final marker" in content
    continued=[slide for slide in deck.slides if any("Full recorded wording" in shape.text for shape in slide.shapes if shape.has_text_frame)]
    body="".join(shape.text for slide in continued for shape in slide.shapes if shape.has_text_frame and abs(shape.top/914400-2.1)<.01)
    assert "W"*600 in "".join(body.split())
    for slide in deck.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    for run in paragraph.runs:
                        assert run.font.size.pt>=8



def test_original_template_terminology_changes_do_not_rewrite_source_names_or_instructions(service,tmp_path):
    import json
    tree=synthetic_tree()
    name="Starting assembly & Disassembly Wizard"
    instruction="Start disassembly — preserve the exact recorded instruction."
    tree.node("root").name=name
    tree.node("motor").instructions[0].text=instruction
    path=Path(service.export(tree,tmp_path/"names.html","html",mode="pathway",pathway_id="synthetic-motor"))
    html=path.read_text(encoding="utf-8")
    payload=json.JSONDecoder().raw_decode(html.split("const ir=",1)[1])[0]
    assert payload["product"]["name"]==name
    assert payload["steps"][0]["input"]["name"]==name
    assert payload["steps"][0]["actions"][0]["text"]==instruction


def test_inventory_numbers_are_presentation_only(service):
    tree=synthetic_tree();before=tree.to_dict()
    guide=service.prepare(tree,mode="pathway",pathway_id="synthetic-motor").guide
    inventory=guide.bill_of_materials
    assert [a.node_id for a in inventory]==[str(i) for i in range(1,len(inventory)+1)]
    assert {a.id for a in inventory}=={a.id for a in guide.terminals}
    assert tree.to_dict()==before


def test_engineering_supplements_summarize_missing_data(service):
    guide=service.prepare(source_cable_tree(),mode="tree").guide
    for process in guide.procedures:
        details=dict(process.details)
        assert "Missing information" not in details
        if "Data completeness" in details:
            assert len(details["Data completeness"])<180
            assert "unknown" in details["Data completeness"]
        for label,value in process.details:
            if label=="Source":assert chr(92) not in value
