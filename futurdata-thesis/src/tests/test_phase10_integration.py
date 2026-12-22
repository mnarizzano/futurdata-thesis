"""Real-widget integration through Commands, normal save/open and document services."""
from copy import deepcopy
from unittest.mock import patch
from PIL import Image
from src.tests.test_tree_editor import editor as editor, tk_root as tk_root
from src.main.examples.engineering_examples import synthetic_tree
from src.main.domain import Artifact, Process, NodePresentation, VisualReference
from src.main.utils.tree_editor_commands import AddTreeNodeCommand, SetTreePresentationCommand
from src.main.utils.tree_commands import AddTreeConnectionCommand
from src.main.views.tree_forms import RecordsEditor
from src.main.services.engineering import analyze_pathway

def test_full_editor_project_analysis_and_exports(editor,tmp_path):
    root,controller,view=editor
    fixture=synthetic_tree()
    for node in (*fixture.artifacts,*fixture.processes):
        empty=Artifact(id=node.id,name="New Artifact") if isinstance(node,Artifact) else Process(id=node.id,name="New Process")
        assert controller.execute(AddTreeNodeCommand(controller.session,empty,NodePresentation()),"Created")
        assert controller.apply_node_properties(node.id,deepcopy(node))
    for edge in fixture.connections:
        assert controller.execute(AddTreeConnectionCommand(controller.session,edge),"Connected")
    controller.layout()
    controller.create_pathway("Motor route")
    controller.choose_pathway_process("root","motor")
    controller.create_pathway("Manual route")
    controller.choose_pathway_process("root","manual")
    motor_route=next(p for p in controller.tree.pathways if p.name=="Motor route")
    controller.activate_pathway(motor_route.id)
    controller.set_display_mode("selected")
    analysis=analyze_pathway(controller.tree,controller.active_pathway())
    assert analysis.duration.value==81 and round(analysis.cost.value,3)==.515
    image=tmp_path/"source.png"; Image.new("RGB",(30,25),"orange").save(image)
    for key in ("root","motor"):
        node=deepcopy(controller.tree.node(key)); node.visuals=[VisualReference(str(image))]
        if isinstance(node,Process): node.instructions[0].visuals=[VisualReference(str(image))]
        controller.apply_node_properties(key,node)
    controller.navigate_to_shape("motor")
    panel=view.properties_panel
    instruction_editor=next(w for w in panel.descendants(panel.sections["Instructions"]) if isinstance(w,RecordsEditor))
    instruction_editor.table.selection_set("0")
    instruction_editor.move(1)
    assert controller.tree.node("motor").instructions[-1].id=="motor-i1"
    before=deepcopy(controller.tree.presentation.nodes["root"])
    position=deepcopy(before); position.x+=40; position.width=300; position.height=130
    controller.execute(SetTreePresentationCommand(controller.session,{"root":position}),"Moved/resized")
    controller.undo(); assert controller.tree.presentation.nodes["root"]==before
    controller.redo(); assert controller.tree.presentation.nodes["root"].width==300
    controller.show_analysis(); controller.analysis_window.update()
    controller.analysis_window.choices.selection_set(0,1); controller.analysis_window.compare()
    path=tmp_path/"project.zip"
    with patch.object(view,"ask_file_path",return_value=str(path)):
        assert controller.save_diagram()
    image.unlink()
    controller.new_diagram()
    with patch.object(view,"ask_file_path",return_value=str(path)):
        controller.import_diagram()
    # ZIP rewrites references portably, retaining all engineering and instructions.
    controller.activate_pathway(motor_route.id)
    assert controller.tree.node("motor").instructions[-1].id=="motor-i1"
    assert controller.image_path(controller.tree.node("root").visuals[0].path).is_file()
    assert analyze_pathway(controller.tree,controller.active_pathway()).duration.value==81
    before=controller.tree.to_dict()
    for fmt in ("html","pptx","docx","md","txt"):
        assert controller.export_document_to(tmp_path/("guide."+fmt),fmt,"pathway",motor_route.id)
    assert controller.export_document_to(tmp_path/"tree.html","html","tree")
    assert controller.export_document_to(tmp_path/"comparison.html","html","comparison",pathway_ids=tuple(p.id for p in controller.tree.pathways))
    assert controller.tree.to_dict()==before
    assert len(view.canvas.edge_items)==len(fixture.connections)
    controller.analysis_window.destroy()

