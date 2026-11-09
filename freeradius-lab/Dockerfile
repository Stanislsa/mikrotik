FROM freeradius/freeradius-server:3.2.10@sha256:337856ea35b77472f15dad159064ce46219a54b499bef5f6a7cba38aefd39fe9
COPY freeradius-lab/entrypoint.sh /usr/local/sbin/radius-lab-entrypoint
RUN chmod 0755 /usr/local/sbin/radius-lab-entrypoint
USER freerad:freerad
CMD ["/usr/local/sbin/radius-lab-entrypoint"]
