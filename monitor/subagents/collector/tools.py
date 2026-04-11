import os

from google.adk.tools.mcp_tool import StdioConnectionParams
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from mcp import StdioServerParameters

# Inherit necessary environment variables for the subprocess,
# especially GOOGLE_APPLICATION_CREDENTIALS
env_vars = os.environ.copy()

gcp_observability_toolset = McpToolset(
    tool_name_prefix="gcp",
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="npx",
            args=["-y", "@google-cloud/observability-mcp"],
            env=env_vars,
        ),
        timeout=30.0,
    ),
)
