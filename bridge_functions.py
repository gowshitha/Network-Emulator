import os
import sys
import socket

def get_bridge_name_and_max_ports():
    if len(sys.argv) != 3:
        print("Usage: python3 bridge.py <bridge_name> <maximum_ports_number>")
        sys.exit(1)

    if len(sys.argv[1]) == 0:
        print("Command error: <bridge_name> cannot be an empty string")
        sys.exit(0)

    if not sys.argv[2].isdigit() and int(sys.argv[2]) > 2:
        print("Command error: <maximum_ports_number> must be a number and more than 2")
        sys.exit(1)

    bridge_name = sys.argv[1]
    max_port = int(sys.argv[2]) - 1

    return bridge_name, max_port

def delete_bridge_info(bridge_name):
    """
    Close the bridge by removing associated files.

    Args:
    - bridge_name (str): The name of the bridge.

    Removes the files associated with the bridge based on the bridge name:
    - Removes the IP address file.
    - Removes the port file.
    """
    ip_address_file_name = '.{}.addr'.format(bridge_name)
    port_file_name = '.{}.port'.format(bridge_name)
    
    if os.path.exists(ip_address_file_name):
        os.remove(ip_address_file_name)
    if os.path.exists(port_file_name):
        os.remove(port_file_name)

def save_bridge_info(bridge_name, ip_address, port_number):
    ip_address_file_name = '.{}.addr'.format(bridge_name)
    port_file_name = '.{}.port'.format(bridge_name)
    # ip_address_file_name = f'.{bridge_name}.addr'
    # port_file_name = f'.{bridge_name}.port'

    with open(ip_address_file_name, 'w') as ip_file:
        ip_file.write(ip_address)

    with open(port_file_name, 'w') as port_file:
        port_file.write(str(port_number))

def does_bridge_exist(bridge_name):
    ip_address_file_name = '.{}.addr'.format(bridge_name)
    # ip_address_file_name = f'.{bridge_name}.addr'

    if os.path.exists(ip_address_file_name):
        print("Bridge with name '{}' already exists.".format(bridge_name))
        exit(1)


def create_server_socket(ip_address, port):
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        server_socket.bind((ip_address, port))
        server_socket.listen()
        print('Server listening on {}:{}'.format(ip_address,port))
        return server_socket
    except Exception as e:
        print("Failed to start server")
        sys.exit(1)
