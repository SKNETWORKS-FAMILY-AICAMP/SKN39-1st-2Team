FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt

COPY streamlit_app.py database.py vehicles.py vehicle_safety.py insurance.py traffic_safety.py faq.py ui_components.py .
COPY .streamlit/config.toml .streamlit/config.toml
COPY static/chasachasa-logo.png static/
COPY data/car_faq.csv data/car_purchase_tips.csv data/traffic_district_boundaries.geojson data/

EXPOSE 8501
USER 10001
CMD ["python", "-m", "streamlit", "run", "streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501"]
