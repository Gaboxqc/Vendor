# Throwaway image for task 1: repeat the source test from Render.
# Task 6 replaces this file with the real app image.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY spikes/probe_sources.py spikes/probe_sources.py
RUN mkdir /app/empty
# Open Render's port at once so the deploy goes live, and run the probe once in the background.
CMD ["sh", "-c", "python spikes/probe_sources.py & exec python -m http.server \"${PORT:-10000}\" --directory /app/empty"]
