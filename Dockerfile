# This image is built in GitHub Actions after the upstream AltServer image
# has been built from source in the same workflow. No GHCR pull of upstream.
FROM altserver-upstream:local

COPY ha-entrypoint.sh /app/ha-entrypoint.sh
COPY ha-web.py /app/ha-web.py
COPY ha-web.conf /etc/supervisor/conf.d/ha-web.conf

RUN chmod 0755 /app/ha-entrypoint.sh /app/ha-web.py

ENTRYPOINT ["/app/ha-entrypoint.sh"]
CMD ["supervisord"]
