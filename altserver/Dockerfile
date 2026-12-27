# The upstream image is built locally by .github/workflows/build-image.yml.
# Do not pull an upstream GHCR image: that image may be private.
FROM altserver-upstream:local

COPY ha-entrypoint.sh /app/ha-entrypoint.sh
COPY ha-web.py /app/ha-web.py
COPY ha-web.conf /etc/supervisor/conf.d/ha-web.conf

RUN chmod 0755 /app/ha-entrypoint.sh /app/ha-web.py

ENTRYPOINT ["/app/ha-entrypoint.sh"]
CMD ["supervisord"]
