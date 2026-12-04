# Training image for Azure ML. Base image from Microsoft Container Registry; in production mirror it into your ACR
# (az acr import) and point FROM at the mirror, so builds never depend on a public registry.
FROM mcr.microsoft.com/azureml/openmpi4.1.0-cuda11.8-cudnn8-ubuntu22.04:latest
COPY conda.yaml /tmp/conda.yaml
RUN conda env update -n base -f /tmp/conda.yaml && conda clean -afy && rm /tmp/conda.yaml
ENV MLFLOW_DISABLE_AGENT_HINT=1 PG_TORCH_THREADS=4
