from typing import List, Dict, Set, Any, Optional
from langchain_core.messages import ToolCall
from dataclasses import dataclass, field
from .uid_utils import uid

@dataclass
class ToolCallWithDeps:
    name: str
    args: Dict[str, Any]
    id: str
    dependencies: List[str] = field(default_factory=list)
    batch: int = 0

    @classmethod
    def from_tool_call(cls, tool_call: ToolCall) -> "ToolCallWithDeps":
        return cls(
            name=tool_call["name"],
            args=tool_call["args"],
            id=tool_call.get("id") or f"tool_{uid(9)}",
        )
    
    def to_tool_call(self) -> ToolCall:
        return ToolCall(name=self.name, args=self.args, id=self.id)

DEPENDENCY_RULES: Dict[str, List[str]] = {
    "set_current_project": ["create_project"],
    "createRecord": ["fetchCollections"],
    "updateRecord": ["fetchCollections"],
    "deleteRecord": ["fetchCollections"],
    "listRecords": ["fetchCollections"],
    "createCollection": ["listProjects"],
    "updateCollection": ["fetchCollections"],
    "deleteCollection": ["fetchCollections"],
    "fetchCollectionData": ["fetchCollections"],
    "createField": ["fetchCollections", "fetchFields"],
    "updateField": ["fetchCollections", "fetchFields"],
    "deleteField": ["fetchCollections", "fetchFields"],
    "fetchFields": ["fetchCollections"],
}

TOOL_NAME_MAPPING: Dict[str, List[str]] = {
    "projectId": ["listProjects", "createProject"],
    "collectionName": ["fetchCollections", "createCollection"],
    "fieldName": ["fetchFields", "createField"],
}

class ToolDependencyResolver:
    def __init__(self, tool_calls: List[ToolCall]):
        self.tool_calls = [
            ToolCallWithDeps.from_tool_call(tc)
            for tc in tool_calls
            if tc.get("name")
        ]

    def resolve(self) -> List[List[ToolCall]]:
        if len(self.tool_calls) <= 1:
            if not self.tool_calls:
                return []
            return [[tc.to_tool_call() for tc in self.tool_calls]]

        self.detect_dependencies()
        self.assign_batches()
        return self.group_by_batch()

    def detect_dependencies(self):
        for current in self.tool_calls:
            dependencies = set()
            
            rule_deps = DEPENDENCY_RULES.get(current.name, [])
            for dep_tool_name in rule_deps:
                dep_tool = next((tc for tc in self.tool_calls if tc.name == dep_tool_name), None)
                if dep_tool and dep_tool.id:
                    dependencies.add(dep_tool.id)
            
            for param_name, possible_dep_tools in TOOL_NAME_MAPPING.items():
                if self.has_parameter(current.args, param_name):
                    for dep_tool_name in possible_dep_tools:
                        dep_tool = next((tc for tc in self.tool_calls if tc.name == dep_tool_name), None)
                        if dep_tool and dep_tool.id != current.id and dep_tool.id:
                            dependencies.add(dep_tool.id)
            
            current.dependencies = list(dependencies)

    def has_parameter(self, args: Any, param_name: str) -> bool:
        if not isinstance(args, dict):
            return False
        
        lower_param_name = param_name.lower()
        
        def check_key(obj: Any) -> bool:
            if not isinstance(obj, dict):
                return False
            for key in obj:
                if key.lower() == lower_param_name:
                    return True
                if isinstance(obj[key], dict):
                    if check_key(obj[key]):
                        return True
            return False
            
        return check_key(args)

    def assign_batches(self):
        visited = set()
        in_progress = set()

        def get_batch(tool_call: ToolCallWithDeps) -> int:
            if not tool_call.id:
                return 0
            
            if tool_call.id in visited:
                return tool_call.batch
            
            if tool_call.id in in_progress:
                return 0
            
            in_progress.add(tool_call.id)
            
            max_dep_batch = 0
            for dep_id in tool_call.dependencies:
                dep = next((tc for tc in self.tool_calls if tc.id == dep_id), None)
                if dep:
                    max_dep_batch = max(max_dep_batch, get_batch(dep) + 1)
            
            tool_call.batch = max_dep_batch
            visited.add(tool_call.id)
            in_progress.remove(tool_call.id)
            
            return tool_call.batch

        for tool_call in self.tool_calls:
            get_batch(tool_call)

    def group_by_batch(self) -> List[List[ToolCall]]:
        batch_map: Dict[int, List[ToolCall]] = {}
        
        for tool_call in self.tool_calls:
            if tool_call.batch not in batch_map:
                batch_map[tool_call.batch] = []
            batch_map[tool_call.batch].append(tool_call.to_tool_call())
            
        if not batch_map:
            return []
            
        max_batch = max(batch_map.keys())
        result = []
        
        for i in range(max_batch + 1):
            if i in batch_map:
                result.append(batch_map[i])
                
        return result

def resolve_tool_dependencies(tool_calls: List[ToolCall]) -> List[List[ToolCall]]:
    resolver = ToolDependencyResolver(tool_calls)
    return resolver.resolve()
