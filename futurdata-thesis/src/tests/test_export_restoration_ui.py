from unittest.mock import patch
from src.tests.test_tree_editor import editor as editor, tk_root as tk_root, install_tree
from src.main.examples.engineering_examples import synthetic_tree
from src.main.views.tree_export_dialog import TreeExportDialog

def test_default_procedural_export_and_advanced_options_are_view_only(editor,tmp_path):
    root,controller,view=install_tree(editor,synthetic_tree())
    controller.activate_pathway("synthetic-motor")
    before=controller.tree.to_dict()
    dialog=TreeExportDialog(root,controller)
    root.update()
    assert dialog.mode.get()=="Selected pathway guide"
    dialog.format.set("pptx")
    dialog.number_options["groups_per_slide"].set("2")
    dialog.engineering.set(False)
    with patch("src.main.views.tree_export_dialog.filedialog.asksaveasfilename",return_value=str(tmp_path/"deck.pptx")):
        with patch.object(controller,"export_document_to",return_value=True) as exported:
            dialog.export()
            options=exported.call_args.args[-1]
            assert options.groups_per_slide==2 and not options.include_engineering
    assert controller.tree.to_dict()==before

def test_invalid_presentation_settings_do_not_prompt_save_or_change_project(editor):
    root,controller,view=install_tree(editor,synthetic_tree())
    controller.activate_pathway("synthetic-motor")
    before=controller.tree.to_dict()
    dialog=TreeExportDialog(root,controller)
    dialog.number_options["groups_per_slide"].set("99")
    with patch("src.main.views.tree_export_dialog.filedialog.asksaveasfilename") as choose:
        dialog.export()
        choose.assert_not_called()
    assert controller.tree.to_dict()==before
    dialog.destroy()

