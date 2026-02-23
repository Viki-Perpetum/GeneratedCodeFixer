FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy analyzer code
COPY . .

# Make main.py executable
RUN chmod +x main.py

ENTRYPOINT ["python", "main.py"]
