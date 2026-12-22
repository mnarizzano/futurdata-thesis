"""Branch hiding is transient view state, never a graph or scientific edit."""
from copy import deepcopy
import pytest
from src.main.domain import Artifact, Process, SeparationTree, TreeConnection
from src.main.examples.engineering_examples import synthetic_tree
from src.main.services.tree_scene import branch_visibility, connectors
from src.main.services.tree_document_export import TreeDocumentExportService
from src.tests.test_tree_editor import editor as editor, tk_root as tk_root, install_tree


def test_visibility_nested_choices_and_disconnected_drafts():
    tree=synthetic_tree();tree.artifacts.append(Artifact(id='orphan',name='Draft'))
    before=deepcopy(tree.to_dict())
    view=branch_visibility(tree,{'manual','motor-inner','missing'})
    assert view.hidden_ids==frozenset({'manual-sheath','manual-inner','manual-split','manual-copper','manual-pvc',
                                       'motor-split','motor-copper','motor-pvc'})
    assert {'root','manual','motor','motor-inner','motor-sheath','orphan'}==set(view.visible_ids)
    assert view.descendant_counts['root']==12
    assert view.descendant_counts['manual']==5
    assert view.child_counts['root']==2
    assert tree.to_dict()==before


def test_deep_projection_is_iterative():
    tree=SeparationTree(artifacts=[Artifact(id='a0')])
    for i in range(1800):
        tree.processes.append(Process(id=f'p{i}'))
        tree.artifacts.append(Artifact(id=f'a{i+1}'))
        tree.connections.extend([TreeConnection(f'a{i}',f'p{i}'),TreeConnection(f'p{i}',f'a{i+1}')])
    view=branch_visibility(tree,{'a0',*[f'p{i}' for i in range(1800)]})
    assert view.visible_ids==frozenset({'a0'})
    assert view.descendant_counts['a0']==3600
    assert len(view.hidden_ids)==3600


def baseline(editor):
    root,c,v=install_tree(editor,synthetic_tree())
    c.activate_pathway('synthetic-motor')
    c.saved_data=c.tree.to_dict();c.refresh();root.update()
    return root,c,v


def test_process_collapse_hides_outputs_edges_and_markers_without_mutation(editor):
    root,c,v=baseline(editor)
    before=deepcopy(c.tree.to_dict());history=(len(c.session.history.history),c.session.history.current_index)
    analysis=c.project_analysis()
    c.set_branch_collapsed('motor',True);root.update()
    assert 'motor' in v.canvas.boxes and 'motor-inner' not in v.canvas.boxes
    assert 'motor' not in v.canvas.marker_items
    assert 'root' in v.canvas.marker_items
    for edge in c.tree.connections:
        assert (edge.id in v.canvas.edge_items)==(edge.source in v.canvas.boxes and edge.target in v.canvas.boxes)
    assert c.tree.to_dict()==before
    assert not c.session.modified
    assert history==(len(c.session.history.history),c.session.history.current_index)
    assert c.project_analysis()==analysis
    assert not v.navigator.tree.item('node:motor','open')


def test_nested_collapse_is_retained_and_expand_all_restores_scene(editor):
    root,c,v=baseline(editor)
    c.set_branch_collapsed('motor-inner',True)
    c.set_branch_collapsed('root',True)
    assert set(v.canvas.boxes)=={'root'}
    c.set_branch_collapsed('root',False)
    assert 'motor-inner' in v.canvas.boxes and 'motor-split' not in v.canvas.boxes
    c.expand_all();root.update()
    assert len(v.canvas.boxes)==13
    assert len(v.canvas.edge_items)==12
    assert not c.collapsed_nodes
    assert v.navigator.tree.item('node:motor-inner','open')


def test_canvas_plus_minus_controls_are_clickable(editor):
    root,c,v=baseline(editor)
    c.navigate_to_shape('motor')
    box=v.canvas.boxes['motor'];v.canvas.center_at(box.x,box.y);root.update()
    for expected in (True,False):
        item=v.canvas.collapse_items['motor'][0];x1,y1,x2,y2=v.canvas.bbox(item)
        x=round((x1+x2)/2-v.canvas.canvasx(0));y=round((y1+y2)/2-v.canvas.canvasy(0))
        assert v.canvas.hit(x,y)==('collapse','motor')
        v.canvas.event_generate('<ButtonPress-1>',x=x,y=y);v.canvas.event_generate('<ButtonRelease-1>',x=x,y=y);root.update()
        assert ('motor' in c.collapsed_nodes)==expected


def test_navigator_native_close_and_open_sync_canvas(editor):
    root,c,v=baseline(editor);nav=v.navigator.tree
    nav.focus('node:motor');nav.item('node:motor',open=False);nav.event_generate('<<TreeviewClose>>');root.update()
    assert 'motor' in c.collapsed_nodes and 'motor-inner' not in v.canvas.boxes
    nav.focus('node:motor');nav.item('node:motor',open=True);nav.event_generate('<<TreeviewOpen>>');root.update()
    assert 'motor' not in c.collapsed_nodes and 'motor-inner' in v.canvas.boxes
    # Closing a derived AND group collapses its owning Process too.
    nav.focus('group:motor:AND');nav.item('group:motor:AND',open=False);nav.event_generate('<<TreeviewClose>>');root.update()
    assert 'motor' in c.collapsed_nodes


def test_navigating_to_hidden_node_reveals_ancestors(editor):
    root,c,v=baseline(editor);c.collapse_all()
    c.navigate_to_shape('motor-copper');root.update()
    assert 'motor-copper' in v.canvas.boxes
    assert not {'root','motor','motor-inner','motor-split'} & c.collapsed_nodes
    assert c.selected_nodes=={'motor-copper'}


def test_fit_select_all_and_measurement_respect_visibility(editor):
    root,c,v=baseline(editor)
    c.set_branch_collapsed('root',True);v.canvas.fit();root.update()
    assert set(v.canvas.boxes)=={'root'}
    assert v.canvas.zoom_factor==pytest.approx(1.5)
    c.select_all();assert c.selected_nodes=={'root'}
    assert len(v.canvas.measure(c.tree,visible_only=False))==13
    routes,markers=connectors(c.tree,v.canvas.boxes)
    assert not routes and not markers
    assert '12 hidden' in v.canvas.itemcget(v.canvas.collapse_items['root'][1],'text')


def test_layout_and_undo_work_with_collapsed_branches(editor):
    root,c,v=baseline(editor);c.set_branch_collapsed('motor',True)
    before=deepcopy(c.tree.presentation)
    c.layout('horizontal');root.update()
    assert len(c.tree.presentation.nodes)==13 and c.tree.presentation!=before
    assert 'motor-inner' not in v.canvas.boxes
    c.undo();root.update()
    assert c.tree.presentation==before
    assert 'motor' in c.collapsed_nodes


def test_collapsed_view_does_not_change_persistence_or_export_membership(editor,tmp_path):
    root,c,v=baseline(editor)
    export=TreeDocumentExportService();before=export.prepare(c.tree,mode='pathway',pathway_id='synthetic-motor')
    c.collapse_all()
    after=export.prepare(c.tree,mode='pathway',pathway_id='synthetic-motor')
    assert after.process_ids==before.process_ids
    assert {a.id for a in after.guide.terminals}=={a.id for a in before.guide.terminals}
    target=tmp_path/'collapsed.json';c.snapshots.save(c.tree,target)
    assert 'collapsed_nodes' not in target.read_text(encoding='utf-8')
    assert c.snapshots.load(target).tree.to_dict()==c.tree.to_dict()


def test_new_project_and_deleted_nodes_do_not_keep_stale_collapse_state(editor):
    root,c,v=baseline(editor);c.set_branch_collapsed('motor',True)
    c.selected_nodes={'motor'};c.delete_selected();root.update()
    assert 'motor' not in c.collapsed_nodes
    # Its disconnected output nodes remain editable.
    assert 'motor-inner' in v.canvas.boxes
    c.undo();c.set_branch_collapsed('root',True)
    c.saved_data=c.tree.to_dict();c.refresh();c.new_diagram();root.update()
    assert not c.collapsed_nodes and not v.canvas.boxes


def test_adding_node_avoids_hidden_occurrences(editor):
    root,c,v=baseline(editor);c.set_branch_collapsed('root',True);v.canvas.fit();root.update()
    cx,cy=v.canvas.viewport_center()
    hidden=c.tree.presentation.nodes['motor']
    hidden.x,hidden.y=cx-260,cy-260
    c.refresh()
    new=c.add_node('artifact');root.update()
    boxes={key:value[0] for key,value in v.canvas.measure(c.tree,visible_only=False).items()}
    a,b=boxes[new.id],boxes['motor']
    assert abs(a.x-b.x)>=(a.width+b.width)/2 or abs(a.y-b.y)>=(a.height+b.height)/2
