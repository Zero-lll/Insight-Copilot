FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 IC_BIND=0.0.0.0 PORT=8080 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && useradd -m -u 10001 agent
RUN pip install --no-cache-dir 'numpy>=2,<3' 'onnxruntime>=1.21,<2' 'tokenizers==0.21.4' 'faiss-cpu>=1.10,<2' 'psutil>=7,<8' packaging 'openai>=1.55,<4' python-dotenv waitress==3.0.2 'pymysql[rsa]>=1.1.2,<2'
COPY --chown=agent outputs/ outputs/
COPY --chown=agent site/ site/
COPY service.py quota.py ./
USER agent
RUN cd outputs/V2 && python -m rag22.bootstrap && cd /app && python service.py --prepare
EXPOSE 8080
CMD ["python","service.py"]
