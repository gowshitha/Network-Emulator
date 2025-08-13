import json
import socket
import threading
import signal
import sys
import random
import time

from bridge_functions import *
from ui_functions import *

# Configurations.
BRIDGE_NAME, MAX_PORTS = get_bridge_name_and_max_ports()

IP_ADDRESS = '127.0.0.1'
PORT = random.randint(1024, 65535)

TIMEOUT = 5 * 60

does_bridge_exist(BRIDGE_NAME)
server_socket = create_server_socket(IP_ADDRESS, PORT)
save_bridge_info(BRIDGE_NAME, IP_ADDRESS, PORT)

# Global variables.
client_sockets = []

self_learning_table = {}

threads = []

shutdown_event = threading.Event()

def handle_client(client_socket, client_ip_address):
	while not shutdown_event.is_set():
		try:
			print('handle_client')

			data = client_socket.recv(1024)

			if data == b'':
				break

			# print(f'Received {data!r} from {client_ip_address}'.format())
			print('Received {} from {}'.format(repr(data), client_ip_address))

			
			frame = json.loads(data.decode('utf-8'))

			print(frame)

			if frame['type'] == 'arp_request':
				# Broadcast data to all other clients
				for client in client_sockets: 
					if client != client_socket:
						client.send(data)

			if frame['type'] == 'arp_reply':
				# Save socket and mac address
				self_learning_table[frame['mac_address']] = {
					"socket": client_socket,
					"create_time": time.time()
				}

				# Broadcast data to all other clients
				for client in client_sockets: 
					if client != client_socket:
						client.send(data)

			if frame['type'] == 'frame_send':
				# Send data to destination
				# TODO check if socket exists
				self_learning_table[frame['destination_mac_address']]["socket"].send(data)

				print('client socket', self_learning_table[frame['destination_mac_address']]["socket"])

				print("Send frame: ", frame)


		except Exception as e:
			# print(f"Error: receiving data from {client_ip_address}", e)
			break
		
	client_sockets.remove(client_socket)        
	client_socket.close()

def shutdown_server(server_socket, signum = None, frame = None):
	try:
		print('Shutting down server... Press enter in Clients as well to terminate')

		shutdown_event.set()

		delete_bridge_info(BRIDGE_NAME)

		for socket in client_sockets:
			socket.send("shutdown".encode('utf-8'))
			# time.sleep(1)
			socket.shutdown(1)
			# socket.close()

		# server_socket.shutdown(0)
		server_socket.close()
		# os._exit(0)

		for thread in threads:
			thread.join()
		sys.exit(1)
	except Exception as e:
		pass



# signal.signal(signal.SIGINT, lambda signum, frame: shutdown_server(signum, frame, server_socket))
signal.signal(signal.SIGINT, lambda signum, frame: shutdown_server1(signum, frame))

def shutdown_server1(signum = None, frame = None):
	# print('Shutting down server...')
	try:
		print('Shutting down server... Press enter in all Clients  as well to terminate')

		shutdown_event.set()

		delete_bridge_info(BRIDGE_NAME)
		# print("ffffff")

		for socket in client_sockets:
			socket.send("shutdown".encode('utf-8'))
			socket.shutdown(0)
				# socket.close()
		# print("ffffffff")

		# server_socket.shutdown(socket)
		server_socket.close()
		# sys.exit(0)
		# os._exit(1)
		
		for thread in threads:
			thread.join()
		sys.exit(1)
	except SystemExit:
		pass
	except Exception as e:
		pass

def setup_listen_for_client_connections(server_socket_local):
	try:
		while not shutdown_event.is_set():
			# Listen for client connections
			client_socket, client_ip_address = server_socket_local.accept()
			print("Connection from {}".format(client_ip_address))

			if len(client_sockets) > MAX_PORTS:
				print("Too many connected stations. Rejecting the connection.")
				client_socket.send("reject".encode('utf-8'))
			else:
				client_socket.send("accept".encode('utf-8'))

				client_sockets.append(client_socket)
				thread = threading.Thread(target=handle_client, args=(client_socket, client_ip_address))
				thread.start()

			threads.append(thread)
	except Exception as e:
		pass
		# print("Error connecting station: ", e)

thread = threading.Thread(target=setup_listen_for_client_connections, args=(server_socket,))
thread.start()

def setup_timeout_for_self_learning_table():
	while not shutdown_event.is_set():
		for mac_address in self_learning_table.keys():
			if time.time() - self_learning_table[mac_address]['create_time'] > TIMEOUT:
				del self_learning_table[mac_address]

		time.sleep(1)

threading.Thread(target=setup_timeout_for_self_learning_table).start()

def get_station_command():
	print('''
Choose a task:
1. Show self learning table.
2. Quit.
	''')

	return input("\n> Enter task number: ")

def task_self_learning_table():
	ui_title("Self learning table")

	if len(self_learning_table) == 0:
		print('...empty...')
	else:
		for mac_address, socket in self_learning_table.items():
			print("mac address: {}".format(mac_address))

	ui_divider()

while not shutdown_event.is_set():
	task = get_station_command()

	if not task.isdigit() or int(task) not in [1, 2, 3, 4, 5, 6, 7]:
		ui_show_error("Error: Invalid task number!")
		continue

	if int(task) == 1:
		task_self_learning_table()
	elif int(task) == 2:
		shutdown_server(server_socket)
