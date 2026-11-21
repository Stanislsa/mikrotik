#!/usr/bin/env python3
import socket
import struct

def test_radius_auth(host, port, secret, username, password):
    """Test RADIUS authentication using raw socket"""
    # Create RADIUS Access-Request packet
    code = 1  # Access-Request
    identifier = 1
    authenticator = b'\x00' * 16  # Simplified
    
    # Attributes
    attributes = b''
    # User-Name (1)
    attributes += struct.pack('!BB', 1, len(username)) + username.encode()
    # User-Password (2) - simplified (not real encryption)
    attributes += struct.pack('!BB', 2, len(password)) + password.encode()
    
    # Build packet
    length = 20 + len(attributes)
    header = struct.pack('!BBH16s', code, identifier, length, authenticator)
    packet = header + attributes
    
    # Send packet
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(5)
    try:
        sock.sendto(packet, (host, port))
        data, addr = sock.recvfrom(1024)
        print(f"Received response from {addr}: {len(data)} bytes")
        if data:
            response_code = data[0]
            print(f"Response code: {response_code}")
            if response_code == 2:
                print("Access-Accept")
            elif response_code == 3:
                print("Access-Reject")
            else:
                print(f"Unknown response code: {response_code}")
        else:
            print("No response")
    except socket.timeout:
        print("Timeout - no response from RADIUS server")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        sock.close()

if __name__ == "__main__":
    test_radius_auth("192.168.88.254", 1812, "MyRadiusSecret2024", "testuser", "testpass")
