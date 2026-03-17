from typing import List, Dict, Any, Optional

def collection_metas_to_markdown(collections: Optional[List[Dict[str, Any]]]) -> str:
    """
    Convert CollectionMeta array to Markdown format
    :param collections: List of CollectionMeta
    :return: Markdown string
    """
    if not collections:
        return ""

    markdown = "## 集合元数据信息\n"

    for collection in collections:
        # Collection title
        title = collection.get("title") or collection.get("name")
        markdown += f"\n### {title}\n"

        # Collection basic info
        markdown += f"- name: {collection.get('name')}\n"
        if collection.get("title"):
            markdown += f"- title: {collection.get('title')}\n"
        
        markdown += f"- autoGenId: {collection.get('autoGenId', True)}\n"
        markdown += f"- inherit: {collection.get('inherit', False)}\n"
        markdown += f"- hidden: {collection.get('hidden', False)}\n"
        
        if collection.get("description"):
            markdown += f"- description: {collection.get('description')}\n"
            
        markdown += f"- logging: {collection.get('logging', True)}\n"
        markdown += f"- primaryKey: {collection.get('filterTargetKey', 'id')}\n"
        
        if collection.get("options"):
            markdown += "- options:\n"
            for key, value in collection["options"].items():
                markdown += f"  - {key}: {value}\n"

        # Add collection fields info
        fields = collection.get("fields")
        if fields:
            markdown += "\n#### 字段\n"
            for field in fields:
                name = field.get("name")
                markdown += f"- {name}:\n"
                markdown += f"  - name: {name}\n"
                
                if field.get("type"):
                    markdown += f"  - type: {field.get('type')}\n"
                if field.get("interface"):
                    markdown += f"  - interface: {field.get('interface')}\n"
                    
                markdown += f"  - required: {field.get('required', False)}\n"
                markdown += f"  - unique: {field.get('unique', False)}\n"
                markdown += f"  - primaryKey: {field.get('primaryKey', False)}\n"
                
                default_val = field.get('defaultValue')
                markdown += f"  - defaultValue: {default_val if default_val is not None else 'null'}\n"
                
                if field.get("description"):
                    markdown += f"  - description: {field.get('description')}\n"
                if field.get("target"):
                    markdown += f"  - target: {field.get('target')}\n"
                if field.get("foreignKey"):
                    markdown += f"  - foreignKey: {field.get('foreignKey')}\n"
                if field.get("targetKey"):
                    markdown += f"  - targetKey: {field.get('targetKey')}\n"
                if field.get("onDelete"):
                    markdown += f"  - onDelete: {field.get('onDelete')}\n"
                
                reverse_field = field.get("reverseField")
                if reverse_field:
                    markdown += "  - reverseField:\n"
                    if reverse_field.get("name"):
                        markdown += f"    - name: {reverse_field.get('name')}\n"
                    if reverse_field.get("type"):
                        markdown += f"    - type: {reverse_field.get('type')}\n"
                    if reverse_field.get("interface"):
                        markdown += f"    - interface: {reverse_field.get('interface')}\n"
                
                ui_schema = field.get("uiSchema")
                if ui_schema:
                    markdown += "  - uiSchema:\n"
                    if ui_schema.get("title"):
                        markdown += f"    - title: {ui_schema.get('title')}\n"
                    if ui_schema.get("width"):
                        markdown += f"    - width: {ui_schema.get('width')}\n"
                    if "showInList" in ui_schema:
                        markdown += f"    - showInList: {ui_schema['showInList']}\n"
                    if "showInDetail" in ui_schema:
                        markdown += f"    - showInDetail: {ui_schema['showInDetail']}\n"
                    if "showInForm" in ui_schema:
                        markdown += f"    - showInForm: {ui_schema['showInForm']}\n"
                    if ui_schema.get("rows"):
                        markdown += f"    - rows: {ui_schema.get('rows')}\n"
                    
                    enum_vals = ui_schema.get("enum")
                    if enum_vals:
                        markdown += "    - enum:\n"
                        # enum might be a list of dicts or objects depending on implementation
                        # Original TS code iterates Object.entries which suggests dict/object
                        # But API spec might return list. Let's handle list of dicts which is common in JSON
                        if isinstance(enum_vals, list):
                            for item in enum_vals:
                                markdown += f"      - {item}\n"
                        elif isinstance(enum_vals, dict):
                            for key, value in enum_vals.items():
                                markdown += f"      - {key}: {value}\n"
                markdown += "\n"

    return markdown
