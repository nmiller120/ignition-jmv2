FROM inductiveautomation/ignition:8.3.9 AS ignition
FROM python:3.12-slim
COPY --from=ignition /usr/local/bin/ignition/data/ /seed/
COPY ignition-init.py /init/ignition-init.py
ENTRYPOINT ["python", "/init/ignition-init.py"]
