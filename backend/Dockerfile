FROM python:3.11-slim
#2 prevent python from writing .pyc files and buffer logs 
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

#3 set the working directory 
WORKDIR /app

#4 copy only requirements first (so docker caches dependencies)
COPY requirements.txt .

#5 Install python packages without cache
RUN pip install --no-cache-dir -r requirements.txt

#6 copy the rest of the code into /app
COPY . .

#7 create a non-root user for security and switch to it.
#  /app belongs to root, so make the uploads folder now and give it to appuser
#  (otherwise every upload fails with "Permission denied: '/app/storage'").
RUN useradd --create-home appuser \
    && mkdir -p /app/storage \
    && chown appuser:appuser /app/storage
USER appuser

#8 telling docker which port fast api listens on.
#  Locally it's 8000; hosts like Render pass the port to use in $PORT, so read it when it's set.
#  --proxy-headers: behind proxies (Vercel -> Render) take the visitor's real IP from X-Forwarded-For,
#  so the per-IP sign-in limit applies to each visitor, not to everyone at once.
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]