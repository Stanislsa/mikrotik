FROM alpine:latest
RUN apk add --no-cache socat
CMD socat UDP-LISTEN:1812,fork,reuseaddr UDP:freeradius:1812 &
    socat UDP-LISTEN:1813,fork,reuseaddr UDP:freeradius:1813
