import os


# Keep test runs local and deterministic. Some environments carry real LangSmith
# credentials, which can leave background upload threads running and cause pytest
# to hang after assertions finish.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ.pop("LANGCHAIN_TRACING_V2", None)
os.environ.pop("LANGSMITH_API_KEY", None)
os.environ.pop("LANGCHAIN_API_KEY", None)
os.environ["LANGSMITH_TEST_TRACKING"] = "false"

try:
    import langsmith.utils as _ls_utils
    import langsmith._internal._context as _ls_context

    _ls_utils.get_env_var.cache_clear()
    _ls_context._GLOBAL_TRACING_ENABLED = False
except Exception:
    pass
