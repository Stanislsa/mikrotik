#!/usr/bin/env python3
import socket
import struct
import time

# RADIUS packet construction
def create_radius_packet():
    # Code: Access-Request (1)
    code = 1
    # Identifier
    identifier = 1
    # Length (will be updated)
    length = 0
    # Authenticator (16 bytes, zero for now)
    authenticator = b'\x00' * 16
    
    # Attributes
    # User-Name (1)
    user_name = b'testuser'
    user_name_attr = struct.pack('!BB', 1, len(user_name) + 2) + user_name
    
    # User-Password (2) - encrypted with secret
    secret = b'MyRadiusSecret2024'
    password = b'testpass'
    # Simple padding for User-Password (not proper encryption, just for test)
    password_padded = password + b'\x00' * (16 - len(password) % 16)
    user_password_attr = struct.pack('!BB', 2, len(password_padded) + 2) + password_padded
    
    # NAS-IP-Address (4)
    nas_ip = socket.inet_aton('192.168.88.1')
    nas_ip_attr = struct.pack('!BB', 4, len(nas_ip) + 2) + nas_ip
    
    # NAS-Port (5)
    nas_port = struct.pack('!I', 0)
    nas_port_attr = struct.pack('!BB', 5, len(nas_port) + 2) + nas_port
    
    # Service-Type (6) = Login-User (1)
    service_type = struct.pack('!I', 1)
    service_type_attr = struct.pack('!BB', 6, len(service_type) + 2) + service_type
    
    attributes = user_name_attr + user_password_attr + nas_ip_attr + nas_port_attr + service_type_attr
    
    # Calculate length
    length = 20 + len(attributes)
    
    # Build header
    header = struct.pack('!BBH', code, identifier, length) + authenticator
    
    return header + attributes

# Send RADIUS packet
def test_radius():
    server = '192.168.88.254'
    port = 1812
    secret = 'MyRadiusSecret2024'
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(5)
    
    packet = create_radius_packet()
    
    print(f"Sending RADIUS Access-Request to {server}:{port}")
    print(f"Packet length: {len(packet)} bytes")
    
    sock.sendto(packet, (server, port))
    
    try:
        data, addr = sock.recvfrom(4096)
        print(f"Received response from {addr}")
        print(f"Response length: {len(data)} bytes")
        print(f"Response code: {data[0]}")
        if data[0] == 2:
            print("Access-Accept received!")
        elif data[0] == 3:
            print("Access-Reject received!")
        else:
            print(f"Unknown response code: {data[0]}")
    except socket.timeout:
        print("Timeout - no response from RADIUS server")
    finally:
        sock.close()

if __name__ == '__main__':
    test_radius()
