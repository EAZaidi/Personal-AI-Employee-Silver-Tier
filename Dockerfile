# ============================================================
# AI Employee — Silver Tier Watchers
# Python 3.13 image for Gmail, LinkedIn, and Filesystem watchers
# ============================================================
FROM python:3.13-slim

# Install dependencies at system level (no venv needed in container)
COPY docker/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Match the exact project directory structure so vault path resolution works:
#   Path(__file__).parent.parent / "AI_Employee_Vault"
#   = /app/watchers/../AI_Employee_Vault
#   = /app/AI_Employee_Vault  ← mounted via docker-compose volume
WORKDIR /app/watchers

# Copy all watcher scripts
COPY watchers/*.py .

# Default command (overridden per service in docker-compose.yml)
CMD ["python", "gmail_watcher.py"]
