ARG BUILD_FROM
FROM ${BUILD_FROM}

COPY ha-run.sh /app/ha-run.sh
COPY ha-web.py /app/ha-web.py

RUN chmod 0755 /app/ha-run.sh /app/ha-web.py

CMD ["/app/ha-run.sh"]
