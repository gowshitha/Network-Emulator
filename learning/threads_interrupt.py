import threading

# A global event to signal the `increaseCount` thread to exit
exit_event = threading.Event()

# A shared variable to store the count value
count = 0

def increaseCount():
    """
    Continuously increments the global `count` variable until the `exit_event` is set.
    """
    global count
    while not exit_event.is_set():
        count += 1

# Create and start the thread to increment the count
increase_count_thread = threading.Thread(target=increaseCount)
increase_count_thread.start()

try:
    # Continuously print the current value of the `count` variable
    while True:
        print(count)
except KeyboardInterrupt:
    # Set the `exit_event` to signal the `increaseCount` thread to exit
    exit_event.set()

# Wait for the `increaseCount` thread to finish
increase_count_thread.join()
