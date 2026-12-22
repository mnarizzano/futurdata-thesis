"""Existing independently persisted catalogs exposed through the controller API."""

from .catalog_controller import CatalogController


class TreeCatalogController(CatalogController):
    def create(self, kind, name, **values):
        if not name or not name.strip():
            raise ValueError("Enter a catalog name")
        methods = {
            "tool": "create_tool",
            "material": "create_material",
            "category": "create_material_category",
            "subcategory": "create_material_subcategory",
            "type": "create_material_type",
        }
        if kind not in methods:
            raise ValueError("Unknown catalog")
        method = getattr(self._repository, methods[kind])
        if kind in ("subcategory", "type"):
            category = values.pop("category_id", None)
            if category is None:
                raise ValueError("Choose a category first")
            return method(category, name.strip(), **values)
        return method(name.strip(), **values)

    def _project_rows(self, kind, local):
        from copy import deepcopy

        supplier = getattr(self, "project_supplier", None)
        if supplier is None:
            return local
        rows = deepcopy(local)
        identifiers = {str(row["id"]) for row in rows}
        for row in supplier().catalogs.get(kind, []):
            if str(row.get("id")) not in identifiers:
                rows.append(deepcopy(row))
        return rows

    def get_all_tools(self):
        return self._project_rows("tools", super().get_all_tools())

    def get_all_materials(self):
        return self._project_rows("materials", super().get_all_materials())

    def get_all_colors(self):
        return self._project_rows("colors", super().get_all_colors())
