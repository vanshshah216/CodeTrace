# Built from the folder above, because the server uses the analyzer: docker build -f server/Dockerfile .
FROM python:3.13-slim AS build
RUN pip install --no-cache-dir uv==0.14.0
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY analyzer/pyproject.toml analyzer/uv.lock analyzer/README.md analyzer/
COPY analyzer/src analyzer/src
COPY server/pyproject.toml server/uv.lock server/README.md server/
COPY server/src server/src
# Exactly the versions of uv.lock, with their checksums
RUN uv sync --project server --frozen --no-dev --no-editable

FROM python:3.13-slim
# Nobody needs these to run the server, but an attacker would like them
RUN pip uninstall -y pip && rm -rf /usr/local/lib/python3.13/ensurepip \
 && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin codetrace \
 && install -d -o codetrace /secrets
COPY --from=build /app/server/.venv /app/server/.venv
COPY server/migrations /app/server/.venv/lib/python3.13/site-packages/codetrace_server/migrations
ENV PATH=/app/server/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOST=0.0.0.0
USER codetrace
ENTRYPOINT ["python", "-m", "codetrace_server"]
