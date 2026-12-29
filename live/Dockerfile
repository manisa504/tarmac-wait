FROM python:3.11-slim
WORKDIR /app
ENV OMP_NUM_THREADS=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src
COPY constraints.txt ./
RUN pip install --no-cache-dir -c constraints.txt numpy pandas scikit-learn google-cloud-firestore==2.21.0
COPY src/tarmac_wait ./src/tarmac_wait
COPY live/model.pkl ./model.pkl
RUN useradd --create-home runner
USER runner
CMD ["python", "-m", "tarmac_wait.live"]
