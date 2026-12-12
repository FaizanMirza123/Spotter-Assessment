import os

bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
# One process keeps the in-memory weather cache and rate-limit counters shared;
# threads cover the I/O-bound waits on HERE and Open-Meteo.
workers = 1
worker_class = "gthread"
threads = 8
timeout = 60
accesslog = "-"
