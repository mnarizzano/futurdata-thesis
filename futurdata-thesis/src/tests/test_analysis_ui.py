from src.tests.test_tree_editor import editor as editor, tk_root as tk_root, install_tree
from src.main.examples.engineering_examples import synthetic_tree
from src.main.domain import AnalysisParameters
from src.main.views.tree_forms import RecordForm

def test_analysis_window_read_only_and_refresh(editor):
    root,controller,view=editor
    install_tree(editor,synthetic_tree())
    controller.activate_pathway("synthetic-motor")
    before=controller.tree.to_dict()
    controller.show_analysis()
    window=controller.analysis_window
    window.update()
    assert window.tables["Balances"].get_children()
    assert window.tables["Pathway"].get_children()
    window.choices.selection_set(0,1)
    window.compare()
    assert window.tables["Comparison"].get_children()
    assert controller.tree.to_dict()==before
    controller.refresh()
    assert controller.tree.to_dict()==before
    window.destroy()

def test_optional_engineering_records_and_booleans_round_trip(editor):
    root,controller,view=editor
    parameters=AnalysisParameters()
    form=RecordForm(view.root,parameters,controller)
    candidate=form.collect()
    assert candidate==parameters
    assert candidate.energy_range is None and candidate.electricity_factor is None
    assert candidate.cost_breakdown_complete is False
    form.destroy()

