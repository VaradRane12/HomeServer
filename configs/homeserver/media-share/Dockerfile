FROM alpine:3.22
RUN apk add --no-cache samba-server samba-common-tools samba-client && adduser -D -H -u 1000 media
COPY smb.conf /etc/samba/smb.conf
COPY start.sh /start.sh
CMD ["/bin/sh", "/start.sh"]
