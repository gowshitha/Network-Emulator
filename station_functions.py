import sys
import socket
import fcntl
import os
import time
from typing import Dict

def get_args():
	# Check the length of sys.argv to verify the number of arguments
	if len(sys.argv) != 5:
		print("Usage: python station.py -no <interface> <routingtable> <hostname>")
		exit(1)

	# Check if the first argument is the -no flag
	is_router = False
	if sys.argv[1] == "-route":
		is_router = True

	# Obtain filenames
	interface_file_name = sys.argv[2]
	routingtable_file_name = sys.argv[3]
	hostname_file_name = sys.argv[4]

	return is_router, interface_file_name, routingtable_file_name, hostname_file_name

def get_interfaces(filename):
	interfaces = []

	with open(filename) as f:
		for line in f:
			line = line.strip()
			
			if not line:
				continue # skip empty lines
			
			name, ip, mask, mac, bridge = line.split()
			
			interfaces.append({'name': name, 
							'ip_address': ip,
							'mask': mask,
							'mac_address': mac,
							'bridge_name': bridge})

	return interfaces

def get_hostnames(filename):
	hostnames = {}

	try:
		with open(filename) as f:
			for line in f:
				parts = line.strip().split()

				if len(parts) >= 2:
					name, ip = parts[0], parts[1]
					hostnames[name] = ip
	except Exception as e:
		print("Error: getting hostnames")
		sys.exit(1)
	
	if hostnames == {}:
		print("Error: No hostnames found in file")
		sys.exit(1)

	return hostnames

def get_routes(filename):
	routes = []

	with open(filename) as f:
		for line in f:
			destination_network_prefix, next_hop_ip_address, network_mask, interface_name = line.strip().split()
			route = {
				"destination_network_prefix": destination_network_prefix,
				"next_hop_ip_address": next_hop_ip_address,
				"network_mask": network_mask,
				"interface_name": interface_name
			}
			routes.append(route)

	return routes

def connect_to_bridges(interfaces):
	sockets = {}

	for interface in interfaces:
		bridge_name = interface['bridge_name']

		try:
			with open('.{}.addr'.format(bridge_name)) as f:
				bridge_ip = f.read()

			with open('.{}.port'.format(bridge_name)) as f:
				bridge_port = int(f.read())
		except FileNotFoundError:
			print("Error opening {} bridge files".format(bridge_name))
			continue

		try:
			with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:

				sock.connect((bridge_ip, bridge_port))

				orig_flags = fcntl.fcntl(sock, fcntl.F_GETFL)
				fcntl.fcntl(sock, fcntl.F_SETFL, orig_flags | os.O_NONBLOCK)

				for i in range(5):
					try:
						data = sock.recv(1024)

						if data.decode() == 'accept':
							print('Connected to {}'.format(bridge_name))
							sockets[interface['name']] = sock

							print(sock)
							break
						elif data.decode() == 'reject':
							print('Rejected from {}'.format(bridge_name))
							break
					except BlockingIOError:
						pass

					time.sleep(2)

				fcntl.fcntl(sock, fcntl.F_SETFL, orig_flags)

				if not data:
					print('Failed to connect to {}'.format(bridge_name))

		except socket.error as e:
			print("Connection error")

	return sockets
