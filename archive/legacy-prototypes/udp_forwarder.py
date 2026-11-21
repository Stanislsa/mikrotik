#!/usr/bin/env python3
import socket
import threading
import sys

def forward_udp(src_port, dst_host, dst_port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(('0.0.0.0', src_port))
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    print(f"Forwarding UDP 0.0.0.0:{src_port} -> {dst_host}:{dst_port}")
    
    while True:
        try:
            data, addr = sock.recvfrom(4096)
            forward_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            forward_sock.sendto(data, (dst_host, dst_port))
            try:
                response, _ = forward_sock.recvfrom(4096)
                sock.sendto(response, addr)
            except socket.timeout:
                pass
            finally:
                forward_sock.close()
        except Exception as e:
            print(f"Error: {e}")
            continue

if __name__ == '__main__':
    # Forward 1812 -> freeradius container
    t1 = threading.Thread(target=forward_udp, args=(1812, '172.21.0.3', 1812))
    t1.daemon = True
    t1.start()
    
    # Forward 1813 -> freeradius container
    t2 = threading.Thread(target=forward_udp, args=(1813, '172.21.0.3', 1813))
    t2.daemon = True
    t2.start()
    
    print("UDP forwarder running...")
    try:
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping...")
