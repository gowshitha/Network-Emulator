import ctypes
import ipaddress
import json
from queue import Queue
import threading
import signal

from station_functions import *
from ui_functions import *

from concurrent.futures import ThreadPoolExecutor

# Global variables
executor = ThreadPoolExecutor()

is_router, interface_file_name, routingtable_file_name, hostname_file_name = get_args()

# Specify LANs this station needs to connected to
interfaces = get_interfaces(interface_file_name)

# Has all devices hostname and associated ip address
hostnames = get_hostnames(hostname_file_name) # {'hostname': 'ip_address'}

# Specify routes for forwarded data.
routes = get_routes(routingtable_file_name)
	 
sockets = {}
threads = []

arp_cache = {}
pending_packets = []

close_program = False

shutdown_event = threading.Event()

signal.signal(signal.SIGINT, lambda signum, frame: shutdown_server1(signum, frame))
def shutdown_server1(signum = None, frame = None):
	ui_show_info("Closing Station. Enter to exit")

	shutdown_event.set()

	# Close sockets.
	for socket in sockets.values():
		if socket: 
			socket.shutdown(0)
	# 		socket.close()
	
	# Close threads.
	for thread in threads:
		if thread != threading.current_thread():
			thread.join()

def get_station_names(interfaces):
	station_names = []

	for interface in interfaces:
		station_names.append(interface['name'])

	return station_names

STATION_NAME = ', '.join(get_station_names(interfaces))

if not is_router:
	ui_title("Welcome to Station: {}".format(STATION_NAME))

# Hostname functions
def get_destination_ip_address():
	station_name = input("\n> Enter station name: ")

	return hostnames.get(station_name, None)

def get_hostname_from_ip(ip, hostnames):

  for name, ipaddr in hostnames.items():
    if ipaddr == ip:
      return name

  return None

def is_in_subnet(ip_address, subnet_address, subnet_mask):
	# subnet = ipaddress.ip_network(f"{subnet_address}/{subnet_mask}", strict=False)
	subnet = ipaddress.ip_network("{}{}".format(subnet_address, '/' + str(subnet_mask)), strict=False)

	ip = ipaddress.ip_address(ip_address)
	return ip in subnet

# interface functions
# TODO : Delete
def get_interface_for_destination(destination_ip_address):
	for route in routes:
		if is_in_subnet(destination_ip_address, route['destination_ip_address'], route['network_mask']):
			return route['interface_name']

	return None

def get_route_for_destination(destination_ip_address):
	for route in routes:
		if is_in_subnet(destination_ip_address, route['destination_network_prefix'], route['network_mask']):
			return route

	return None

def is_ip_assigned_to_interface(ip):
	for interface in interfaces:
		# print('is_ip_assigned_to_interface, interface:', interface)

		if interface['ip_address'] == ip:
			return True

	return False

def get_mac_for_ip_from_interface(ip):
	for interface in interfaces:
		if interface['ip_address'] == ip:
			return interface['mac_address']

	return None
	
# Packet functions.
def create_packet(source_ip_address, destination_ip_address, next_hop_ip_address, message):
	return {
		'source_ip_address': source_ip_address, 
		'destination_ip_address': destination_ip_address,
		'next_hop_ip_address': next_hop_ip_address,
		'message': message
	}

def send_packet(socket, source_mac_address, destination_mac_address, packet):
	frame = {
		'type': 'frame_send',
		'source_mac_address': source_mac_address,
		'destination_mac_address': destination_mac_address,
		'packet': packet
	}

	socket.send(json.dumps(frame).encode())

	ui_show_success('Message sent!')

	ui_divider()

# ARP functions.
def mac_from_arp_cache(ip):
	if ip in arp_cache:
		return arp_cache[ip]
	else:
		return None

def send_arp_request(interface_name, ip_address):
	frame = {
		'type': 'arp_request',
		'mac_address': 'ff:ff:ff:ff:ff:ff',
		'ip_address': ip_address
	}
	socket = sockets.get(interface_name, None)

	if socket is None:
		return

	# print('send_arp_request frame', frame)

	sockets[interface_name].send(json.dumps(frame).encode())

# TODO: Move function to station_functions module
def send_arp_reply(bridge_socket, mac_address, ip_address):
	frame = {
		'type': 'arp_reply',
		'mac_address': mac_address,
		'ip_address': ip_address
	}
	
	# TODO: - Handle socket exception
	bridge_socket.send(json.dumps(frame).encode())

def task_quit(message = "Closing station."):
	ui_show_info(message)

	shutdown_event.set()

	# Close sockets.
	for socket in sockets.values():
		if socket: 
			socket.shutdown(0)
	# 		socket.close()
	
	# Close threads.
	for thread in threads:
		if thread != threading.current_thread():
			thread.join()

def handle_bridge_communication(bridge_socket):
	while not shutdown_event.is_set():
		try:
			data = bridge_socket.recv(1024)
			# print(f'Station received data: {data!r} from {bridge_socket.getpeername()}')

			if data == b'':
				break

			if data.decode('utf-8') == 'shutdown':
				print()
				task_quit("Station disconnected from bridge, press enter to exit.")
				break

			frame = json.loads(data.decode('utf-8'))

			if frame['type'] == 'arp_request':
				# print('arp_request', frame)

				if is_ip_assigned_to_interface(frame['ip_address']):
					mac_address = get_mac_for_ip_from_interface(frame['ip_address'])

					# print('arp_request mac_address', mac_address)

					if mac_address:
						send_arp_reply(bridge_socket, mac_address, frame['ip_address'])

			if frame['type'] == 'arp_reply':
				arp_cache[frame['ip_address']] = frame['mac_address']

				# Search packet from pending packets
				for packet in pending_packets:
					if packet['next_hop_ip_address'] == frame['ip_address']:
						# print('Found packet in pending packets:', packet)

						send_packet(
							bridge_socket,
							get_mac_for_ip_from_interface(packet['source_ip_address']),
				  			frame['mac_address'],
							packet
						)

						pending_packets.remove(packet)

						break

			if frame['type'] == 'frame_send':
				packet = frame['packet']

				if is_router:
					send_message(
						message = packet['message'],
						source_ip_address = packet['source_ip_address'],
						destination_ip_address = packet['destination_ip_address'], 
					)
				else:
					ui_show_success('Message received!')
					ui_divider()
					# print(f"Message: {packet['message']}.\nFrom station: {get_hostname_from_ip(packet['source_ip_address'], hostnames)}")
					print("Message: {}.\nFrom station: {}".format(packet['message'], get_hostname_from_ip(packet['source_ip_address'], hostnames)))

					ui_divider()

		except Exception as e:
			# print(f"Error: receiving data from {bridge_socket.getpeername()}", e)
			break

def connect_to_bridges(interfaces):
	sockets = {}

	bridge_details = []

	for interface in interfaces:
		bridge_name = interface['bridge_name']

		try:
			with open('.{}.addr'.format(bridge_name)) as f:
				bridge_ip = f.read()

			with open('.{}.port'.format(bridge_name)) as f:
				bridge_port = int(f.read())
		except FileNotFoundError:
			print("Error opening {} bridge files".format(bridge_name))
			sys.exit(1)
			
		bridge_details.append({
			'name': interface['bridge_name'],
			'ip': bridge_ip,
			'port': bridge_port,
			'station_name': interface['name'],
		})

	for bridge in bridge_details:
		try:
			bridge_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
			bridge_socket.connect((bridge['ip'], bridge['port']))
			# bridge_socket.settimeout(5)

			orig_flags = fcntl.fcntl(bridge_socket, fcntl.F_GETFL)
			fcntl.fcntl(bridge_socket, fcntl.F_SETFL, orig_flags | os.O_NONBLOCK)

			data = None

			for i in range(5):
				try:
					data = bridge_socket.recv(1024)

					if data.decode() == 'accept':
						break
					elif data.decode() == 'reject':
						pass
				except BlockingIOError:
					pass

				time.sleep(2)

			fcntl.fcntl(bridge_socket, fcntl.F_SETFL, orig_flags)

			if not data:
				print("Failed to connect to bridge {}".format(bridge['name']))
				bridge_socket.close()
			else:
				if(data.decode() == 'accept'):
					ui_show_success("Connected to {}".format(bridge['name']))
					sockets[bridge['station_name']] = bridge_socket

					thread = threading.Thread(target=handle_bridge_communication, args=(bridge_socket, ))
					thread.start()

					threads.append(thread)
				elif(data.decode() == 'reject'):
					print("Rejected from {}".format(bridge['name']))

		except socket.error as e:
			print("Connection error")
			bridge_socket.close()

	return sockets

sockets = connect_to_bridges(interfaces)

def send_message(
		message = '',
		source_ip_address = None,
		destination_ip_address = None
	):

	if destination_ip_address is None:
		ui_show_error("Error: Station name not found!")
	else:
		# station_name = get_interface_for_destination(destination_ip_address)

		route = get_route_for_destination(destination_ip_address)

		station_name = route['interface_name']

		bridge_socket = sockets.get(station_name, None)

		if bridge_socket is None:
			ui_show_error("Error: No bridge found for station {}".format(station_name))
		else:
			if source_ip_address is None:
				source_ip_address = hostnames.get(station_name, None)

			next_hop_ip_address = route['next_hop_ip_address']

			if next_hop_ip_address == '0.0.0.0':
				next_hop_ip_address = destination_ip_address
			
			packet = create_packet(source_ip_address, destination_ip_address, next_hop_ip_address, message)
			
			source_mac_address = get_mac_for_ip_from_interface(source_ip_address)
			destination_mac_address = mac_from_arp_cache(next_hop_ip_address)
			
			if destination_mac_address is None:
				pending_packets.append(packet)
				send_arp_request(station_name, next_hop_ip_address)
			else:
				send_packet(bridge_socket, source_mac_address, destination_mac_address, packet)

def get_station_command():
	print('''
Choose a task:
1. Send message.
2. Show ARP cache.
3. Show routing tables.
4. Show interfaces.
5. Show hosts.
6. Show pending packets.
7. Quit.
	''')

	return input("\n> Enter task number: ")

def get_router_command():
	print('''
Choose a task:
1. Show ARP cache..
2. Show pending packets.
3. Quit.
4. Show routing tables.
5. Show interfaces.
6. Show hosts.
	''')

	return input("\n> Enter task number: ")

# Tasks
def task_send_message():
	message = input("\n> Enter message: ")
	destination_ip_address = get_destination_ip_address()

	send_message(
		message = message,
		destination_ip_address = destination_ip_address
	)

def task_show_arp_cache():
	ui_title("ARP cache")

	if len(arp_cache.items()) == 0:
		print('ARP cache empty!')
		return
	
	for ip, mac in arp_cache.items():
		print('ip: {} - mac: {}'.format(ip,mac))

def task_show_routing_tables():
	ui_title("Routing tables")

	for route in routes:
		# print(f"destinaton network interface: {route['destination_network_prefix']} - next hop: {route['next_hop_ip_address']} - network mask: {route['network_mask']} - interface: {route['interface_name']}")
		print("destination network interface: {} - next hop: {} - network mask: {} - interface: {}".format(
    route['destination_network_prefix'], route['next_hop_ip_address'], route['network_mask'], route['interface_name']
))

	
		ui_divider()
	
def task_show_interfaces():
	ui_title("Interfaces")

	for interface in interfaces:
		# print(f"name: {interface['name']} - ip: {interface['ip_address']} - mac: {interface['mac_address']}")
		print("name: {} - ip: {} - mac: {}".format(interface['name'], interface['ip_address'], interface['mac_address']))

	
	ui_divider()	

def task_show_hosts():
	ui_title("Hosts")

	for hostname, ip in hostnames.items():
		print("hostname: {} - ip: {}".format(hostname,ip))
	
	ui_divider()

def task_show_pending_packets():
	ui_title("Pending packets")

	if len(pending_packets) == 0:
		print('Pending packets empty!')
	else:
		for packet in pending_packets:
			print(packet)

	ui_divider()

def user_interface():
	try:
		while not shutdown_event.is_set():
			if not is_router:
				task = get_station_command()

				if shutdown_event.is_set():
					break

				if not task.isdigit() or int(task) not in [1, 2, 3, 4, 5, 6, 7]:
					ui_show_error("Error: Invalid task number!")
					continue

				if int(task) == 1:
					task_send_message()
				elif int(task) == 2:
					task_show_arp_cache()
				elif int(task) == 3:
					task_show_routing_tables()
				elif int(task) == 4:
					task_show_interfaces()
				elif int(task) == 5:
					task_show_hosts()
				elif int(task) == 6:
					task_show_pending_packets()
				elif int(task) == 7:
					task_quit()
					break
			else:
				task = get_router_command()

				if shutdown_event.is_set():
					break

				if not task.isdigit() or int(task) not in [1, 2, 3, 4, 5, 6]:
					ui_show_error("Error: Invalid task number!")
					continue

				if int(task) == 1:
					task_show_arp_cache()
				elif int(task) == 2:
					task_show_pending_packets()
				elif int(task) == 3:
					task_quit()
				elif int(task) == 4:
					task_show_routing_tables()
				elif int(task) == 5:
					task_show_interfaces()
				elif int(task) == 6:
					task_show_hosts()
	except KeyboardInterrupt:
		task_quit()

def main():
	thread = threading.Thread(target=user_interface)
	thread.start()

	threads.append(thread)

if __name__ == '__main__':
	main()
