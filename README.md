# Digital Monitoring Agent

An automated monitoring and reporting pipeline built with the [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/).

## Goal
This project provides an intelligent, scheduled monitoring system that automatically collects warnings and errors from GCP observability tools across multiple designated projects, clusters them into meaningful issues using Gemini, and dispatches a localized (French) summary report via email to configured stakeholders.

## Architecture
The agent is designed as a sequential pipeline consisting of four sub-agents:
1. **Request Agent**: Parses natural language requests (e.g., "Analyze logs from the past 24 hours") to determine the exact lookback window.
2. **Collector Agent**: Uses the `@google-cloud/observability-mcp` to gather logs, warnings, and errors from GCP projects.
3. **Analyst Agent**: Evaluates the raw findings, grouping similar issues semantically, and formatting them into a structured cluster schema.
4. **Reporter Agent**: Generates a final Markdown report and emails it to the team using SMTP.

For production, the agent is wrapped in a FastAPI application (`main.py`) designed to be deployed to **Google Cloud Run** and invoked periodically by **Google Cloud Scheduler**.

## Setup Guide

### Prerequisites
- Python 3.12 or higher
- [uv](https://docs.astral.sh/uv/) for fast dependency management
- Node.js/npm (for the Observability MCP server)
- A Google Cloud Project with the necessary permissions

### Installation
1. Clone the repository and navigate to the root directory.
2. Sync the dependencies:
   ```bash
   uv sync
   ```
3. Set up your environment variables by copying the example or creating a `.env` file in the root:
   ```env
   GOOGLE_API_KEY="your-gemini-api-key"
   GMAIL_USER="your-email@example.com"
   GMAIL_PASSWORD="your-app-password"
   ```

### Configuration
Configuration is managed via two YAML files in the `docs/` directory:
- `docs/tma_projects.yaml`: Defines the GCP projects, repositories, and specific recipients to monitor.
- `docs/monitoring_config.yaml`: Sets global settings like timezone and default report recipients.

## Development

You can run the agent locally in two different ways depending on your needs.

### 1. Interactive Web Interface (ADK Playground)
For debugging the agent's thought process, inspecting state transitions, and interacting with it via chat:
```bash
uv run adk web monitor/
```
This will start a local web server (usually at `http://localhost:8080`).

### 2. Local API Server
To test the FastAPI wrapper that will be used in production (e.g., triggering it via `curl` or Postman):
```bash
uv run python main.py
```
This starts the Uvicorn server on `http://0.0.0.0:8080`. You can trigger a run via:
```bash
curl -X POST http://localhost:8080/run-monitor \
     -H "Content-Type: application/json" \
     -d '{"prompt": "Analyze logs from the past 2 hours"}'
```

## Deployment

The application is designed to be deployed as a stateless batch service on **Google Cloud Run**, triggered by **Cloud Scheduler**.

### 1. Deploy to Cloud Run
Use the ADK CLI to containerize and deploy the application:
```bash
uv run adk deploy cloud_run --project=YOUR_PROJECT_ID --region=YOUR_REGION .
```
*Note: Make sure to restrict access by disabling unauthenticated invocations during deployment to ensure only your Cloud Scheduler can trigger the job.*

### 2. Configure Cloud Scheduler
Set up a Cloud Scheduler job to hit your new endpoint securely:
1. Target: **HTTP**
2. URL: `https://<YOUR_CLOUD_RUN_URL>/run-monitor`
3. Method: **POST**
4. Body: `{"prompt": "Analyze logs from the past 24 hours"}`
5. Auth header: Select **Add OIDC token** and provide a service account that has the `roles/run.invoker` permission on your Cloud Run service.