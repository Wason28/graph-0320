from typing import Any, Dict, List, Optional
from ..services.collection_service import CollectionService
from ..services.field_service import FieldService

async def build_context_with_collections(
    token: str,
    project_id: str,
    thread_id: str,
    user_context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    collection_service = CollectionService(token)
    field_service = FieldService(token)

    # Fetch all collections
    collections = await collection_service.fetch_collections(project_id)
    
    collection_metas = []
    
    for collection in collections:
        collection_name = collection.get("name")
        if collection_name:
            # We need to fetch fields for each collection
            # Note: This might be slow if there are many collections. 
            # In production, consider parallel execution or bulk fetch if API supports.
            try:
                fields = await field_service.fetch_fields(collection_name)
                # Merge fields into collection object
                # In Python, dict update works well
                collection_with_fields = collection.copy()
                collection_with_fields["fields"] = fields
                collection_metas.append(collection_with_fields)
            except Exception as e:
                print(f"Warning: Failed to fetch fields for {collection_name}: {e}")
                # Still add collection but with empty fields? Or skip?
                # Original code seems to skip if name is missing, but here fetchFields might fail.
                # Let's add it with empty fields to be safe.
                collection_with_fields = collection.copy()
                collection_with_fields["fields"] = []
                collection_metas.append(collection_with_fields)

    context = {
        "token": token,
        "project_id": project_id,
        "thread_id": thread_id,
        "collections": collection_metas
    }
    
    if user_context:
        context.update(user_context)
        
    return context
