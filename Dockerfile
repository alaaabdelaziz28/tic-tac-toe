# The steps to build the image of your server. Docker runs them from top to bottom.

# 1. Start from a small Linux system that already has Python 3.13.
FROM python:3.13-slim

# 2. Work in the folder /app inside the image.
WORKDIR /app

# 3. Install the libraries. This is before step 4 on purpose:
#    if you change only your code, Docker does not install the libraries again.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy your code into the image.
COPY api.py database.py game_logic.py security.py ./
COPY frontend ./frontend

# 5. The command that runs when the container starts.
#    "run" is for normal use. "dev" (restart after each change) is for writing code.
CMD ["fastapi", "run", "api.py", "--port", "8000"]
