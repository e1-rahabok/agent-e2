# The public Agent E2 service on Vercel's container runtime (R-E2-038, DESIGN-16). The image holds the service and the
# knowledge it reads, nothing else: no benchmark, no project folder, no books.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    AGENT_E2_REQUIRE_SECRET=1 \
    AGENT_E2_TRACE_DIR=/tmp/agent-e2-traces

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ai-knowledge ai-knowledge
COPY harness harness

# Vercel sends traffic to the port in PORT, 80 when it is not set. The service refuses to start with no caller secret.
CMD ["sh", "-c", "exec python3 harness/answer_service.py --host 0.0.0.0 --port ${PORT:-80}"]
