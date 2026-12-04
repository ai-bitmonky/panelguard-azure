# Serving image for the Azure ML managed online endpoint. CI copies the built wheel (dist/panelguard-*.whl) into
# this folder before `az ml environment create`. Mirror the base image into your ACR for locked-down networks.
FROM mcr.microsoft.com/azureml/minimal-ubuntu22.04-py311-cpu-inference:latest
COPY requirements.txt /tmp/requirements.txt
COPY *.whl /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt && pip install --no-cache-dir --no-deps /tmp/*.whl && rm /tmp/*.whl
ENV PG_ORT_THREADS=2 PG_ENV=prod
