import os
import re
from typing import Dict, Any, List, Optional


class PromptTemplateLoader:
    _instance: Optional["PromptTemplateLoader"] = None

    def __init__(self) -> None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.templates_root = os.path.join(base_dir, "prompt_templates")
        self.cache: Dict[str, str] = {}

    @classmethod
    def get_instance(cls) -> "PromptTemplateLoader":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load_sync(self, template_path: str, extension: str = ".md") -> str:
        cache_key = f"{template_path}{extension}"
        if cache_key in self.cache:
            return self.cache[cache_key]

        file_path = os.path.join(self.templates_root, f"{template_path}{extension}")
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                self.cache[cache_key] = content
                return content
        except FileNotFoundError:
            print(f"Warning: Template not found at {file_path}")
            return ""

    def clear_cache(self, template_path: Optional[str] = None, extension: str = ".md") -> None:
        if template_path:
            cache_key = f"{template_path}{extension}"
            self.cache.pop(cache_key, None)
            return
        self.cache.clear()

    def set_templates_root(self, root_path: str) -> None:
        self.templates_root = root_path
        self.cache.clear()


prompt_template_loader = PromptTemplateLoader.get_instance()


def _skills_root() -> str:
    current_file = os.path.abspath(__file__)
    utils_dir = os.path.dirname(current_file)
    graph_dir = os.path.dirname(utils_dir)
    src_dir = os.path.dirname(graph_dir)
    project_dir = os.path.dirname(src_dir)
    return os.path.join(project_dir, "skills")


def _repo_root() -> str:
    current_file = os.path.abspath(__file__)
    utils_dir = os.path.dirname(current_file)
    graph_dir = os.path.dirname(utils_dir)
    src_dir = os.path.dirname(graph_dir)
    project_dir = os.path.dirname(src_dir)
    return project_dir


def _parse_frontmatter_name(content: str) -> str | None:
    if not content.startswith("---"):
        return None
    parts = content.split("---", 2)
    if len(parts) < 3:
        return None
    header = parts[1]
    m = re.search(r'^\s*name:\s*"?([^"\n]+)"?\s*$', header, flags=re.MULTILINE)
    return m.group(1).strip() if m else None


def _resolve_skill_file(skill_name: str) -> str | None:
    root = _skills_root()

    # Preferred layout: skills/custom/<name>/SKILL.md (or public)
    candidates = [
        os.path.join(root, "custom", skill_name, "SKILL.md"),
        os.path.join(root, "public", skill_name, "SKILL.md"),
        os.path.join(root, skill_name, "SKILL.md"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path

    # Backward compatibility: a single skills/SKILL.md with frontmatter name.
    legacy = os.path.join(root, "SKILL.md")
    if os.path.exists(legacy):
        try:
            with open(legacy, "r", encoding="utf-8") as f:
                legacy_content = f.read()
            if _parse_frontmatter_name(legacy_content) == skill_name:
                return legacy
        except Exception:
            return legacy

    return None


def load_skill(skill_name: str, *, inline_refs: bool = True) -> str:
    """Load a skill by name (SKILL.md).

    Args:
        skill_name: Skill name from YAML frontmatter `name:`.
        inline_refs: If True, inline linked markdown references. If False,
            return only the skill's SKILL.md content (frontmatter removed),
            leaving references to be loaded on-demand by a dedicated tool.
    """
    skill_file = _resolve_skill_file(skill_name)
    if not skill_file:
        print(f"Warning: Skill '{skill_name}' not found under {_skills_root()}")
        return ""

    skills_root = _skills_root()
    try:
        with open(skill_file, "r", encoding="utf-8") as f:
            content = f.read()
        if inline_refs:
            content = _embed_skill_references(
                content,
                base_dir=os.path.dirname(skill_file),
                skills_root=skills_root,
                repo_root=_repo_root(),
            )
        content = _remove_frontmatter(content)
        return content
    except FileNotFoundError:
        print(f"Warning: Skill not found at {skill_file}")
        return ""
    except Exception as e:
        print(f"Warning: Failed to load skill '{skill_name}' at {skill_file}: {e}")
        return ""

def _embed_skill_references(content: str, *, base_dir: str, skills_root: str, repo_root: str) -> str:
    """Inline referenced markdown files linked from a skill.

    Supports nested references. Paths are resolved as:
    - @skills/<path>: relative to skills root
    - @repo/<path>: relative to repo root
    - otherwise: relative to the current file directory (base_dir)
    """

    link_pattern = r"\[([^\]]+)\]\(([^)]+\.md)\)"
    visited: set[str] = set()

    def _strip_frontmatter(md: str) -> str:
        # Remove leading YAML frontmatter if present.
        if md.startswith("---"):
            parts = md.split("---", 2)
            if len(parts) >= 3:
                return parts[2].strip()
        return md

    def _resolve_path(path: str, current_dir: str) -> str:
        if path.startswith("@skills/"):
            return os.path.normpath(os.path.join(skills_root, path[len("@skills/") :]))
        if path.startswith("@repo/"):
            return os.path.normpath(os.path.join(repo_root, path[len("@repo/") :]))
        return os.path.normpath(os.path.join(current_dir, path))

    def _inline(md: str, current_dir: str, depth: int) -> str:
        if depth <= 0:
            return md

        def replace_link(match):
            relative_path = match.group(2)
            full_path = _resolve_path(relative_path, current_dir)
            if full_path in visited:
                return match.group(0)
            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    visited.add(full_path)
                    referenced = _strip_frontmatter(f.read())
            except FileNotFoundError:
                return match.group(0)
            except Exception:
                return match.group(0)

            referenced = _inline(referenced, os.path.dirname(full_path), depth - 1)
            return f"\n\n---\n\n{referenced}"

        return re.sub(link_pattern, replace_link, md)

    return _inline(content, base_dir, depth=8)

def _remove_frontmatter(content: str) -> str:
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            return parts[2].strip()
    return content

def format_context_string(context: Dict[str, Any]) -> str:
    if not context:
        return "No specific context provided."
        
    lines = []
    
    if context.get("project_id"):
        lines.append(f"- **Current Project ID**: {context['project_id']}")
        
    if context.get("collections"):
        lines.append("- **Existing Collections**:")
        for col in context["collections"]:
            name = col.get("name", "Unknown")
            title = col.get("title", name)
            lines.append(f"  - {title} ({name})")
            if col.get("fields"):
                field_names = [f"{f.get('uiSchema', {}).get('title', f.get('name'))}({f.get('name')})" for f in col["fields"]]
                lines.append(f"    Fields: {', '.join(field_names)}")
    
    if context.get("pages"):
        lines.append("- **Existing Pages**:")
        for page in context["pages"]:
            lines.append(f"  - {page.get('title')} ({page.get('name')})")
            
    if context.get("flows"):
        lines.append("- **Existing Workflows**:")
        for flow in context["flows"]:
            lines.append(f"  - {flow.get('title')} (ID: {flow.get('id')})")
            
    for k, v in context.items():
        if k not in ["project_id", "collections", "pages", "flows", "token", "thread_id"]:
            lines.append(f"- **{k}**: {v}")
            
    return "\n".join(lines)

def _tool_schema(tool: Any) -> Dict[str, Any]:
    args_schema = getattr(tool, "args_schema", None)
    if not args_schema:
        return {}
    if hasattr(args_schema, "model_json_schema"):
        return args_schema.model_json_schema()
    if hasattr(args_schema, "schema"):
        return args_schema.schema()
    return {}


def build_tools_info(tools: List[Any]) -> str:
    if not tools:
        return "当前没有可用工具。"

    info = ["## Available Tools"]
    for index, tool in enumerate(tools):
        name = getattr(tool, "name", f"tool_{index + 1}")
        description = getattr(tool, "description", "") or "No description."
        info.append(f"### {index + 1}. {name}")
        info.append(description)
        schema = _tool_schema(tool)
        properties = schema.get("properties", {})
        required_fields = set(schema.get("required", []))
        if properties:
            info.append("Arguments:")
            for prop_name, prop_schema in properties.items():
                desc = prop_schema.get("description", "")
                req = " (Required)" if prop_name in required_fields else " (Optional)"
                info.append(f"- `{prop_name}`: {desc}{req}")
        info.append("")
    return "\n".join(info)


def replace_placeholders(template: str, values: Dict[str, str]) -> str:
    result = template
    for key, value in values.items():
        result = result.replace(f"{{{key}}}", value)
    return result


class BasePromptBuilder:
    def __init__(self, context: Optional[Dict[str, Any]] = None):
        self.context = context or {}

    def build_contextual_info(self) -> str:
        return format_context_string(self.context)


class BaseToolEnabledPromptBuilder(BasePromptBuilder):
    def __init__(self, context: Optional[Dict[str, Any]] = None, tools: Optional[List[Any]] = None):
        super().__init__(context)
        self.tools = tools or []

    def get_filtered_tools(self) -> List[Any]:
        return list(self.tools)

    def build_tools_info(self) -> str:
        return build_tools_info(self.get_filtered_tools())


class TemplatePromptBuilder(BaseToolEnabledPromptBuilder):
    prompt_id = "base"
    template_path = ""

    def load_template(self) -> str:
        return prompt_template_loader.load_sync(self.template_path)

    def get_replacements(self) -> Dict[str, str]:
        return {
            "context": self.build_contextual_info(),
            "toolsInfo": self.build_tools_info(),
        }

    def build_system_prompt(self) -> str:
        template = self.load_template()
        return replace_placeholders(template, self.get_replacements())

    def get_prompt_id(self) -> str:
        return self.prompt_id


class ProductDesignPromptBuilder(TemplatePromptBuilder):
    prompt_id = "product_design"
    template_path = "product_design/product_design_combined"

    def load_template(self) -> str:
        skill_content = load_skill("graph-product-design")
        if skill_content:
            return skill_content
        return super().load_template()


class DataStructurePromptBuilder(TemplatePromptBuilder):
    prompt_id = "data_structure"
    template_path = "data_structure/data_structure_combined"

    def load_template(self) -> str:
        skill_content = load_skill("graph-data-structure", inline_refs=False)
        if skill_content:
            return skill_content
        return super().load_template()


class DataFlowPromptBuilder(TemplatePromptBuilder):
    prompt_id = "data_flow"
    template_path = "data_flow/data_flow_combined"

    def load_template(self) -> str:
        # Prefer graph-specific skill; load references on-demand (do NOT inline all docs).
        skill_content = load_skill("graph-data-flow", inline_refs=False)
        if not skill_content:
            skill_content = load_skill("nocobase-workflow-builder", inline_refs=False)
        if skill_content:
            return skill_content
        return super().load_template()


class DataPagePromptBuilder(TemplatePromptBuilder):
    prompt_id = "data_page"
    template_path = "data_page/data_page_combined"

    def load_template(self) -> str:
        skill_content = load_skill("graph-data-page", inline_refs=False)
        if skill_content:
            return skill_content
        raise FileNotFoundError("graph-data-page skill is required for data_page prompts")


class SimplePromptBuilder(TemplatePromptBuilder):
    prompt_id = "simple"
    template_path = "simple/simple_base"

    def load_template(self) -> str:
        skill_content = load_skill("graph-simple-response")
        if skill_content:
            return skill_content
        return super().load_template()


class CoordinatorPromptBuilder(TemplatePromptBuilder):
    prompt_id = "coordinator"
    template_path = "coordinator/coordinator_base"

    def load_template(self) -> str:
        skill_content = load_skill("graph-coordinator")
        if skill_content:
            return skill_content
        return super().load_template()


def build_product_design_prompt(context: Dict[str, Any], tools: List[Any]) -> str:
    return ProductDesignPromptBuilder(context, tools).build_system_prompt()


def build_data_structure_prompt(context: Dict[str, Any], tools: List[Any]) -> str:
    return DataStructurePromptBuilder(context, tools).build_system_prompt()


def build_data_flow_prompt(context: Dict[str, Any], tools: List[Any]) -> str:
    return DataFlowPromptBuilder(context, tools).build_system_prompt()


def build_data_page_prompt(context: Dict[str, Any], tools: List[Any]) -> str:
    return DataPagePromptBuilder(context, tools).build_system_prompt()


def build_simple_prompt(context: Dict[str, Any], tools: List[Any]) -> str:
    return SimplePromptBuilder(context, tools).build_system_prompt()


def build_coordinator_prompt(context: Dict[str, Any], tools: List[Any]) -> str:
    return CoordinatorPromptBuilder(context, tools).build_system_prompt()
