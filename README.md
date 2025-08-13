# Network emulator project.

## Running the project.
Run below command at the root of the project in a terminal. python3 should be installed. 

# Bridge
```bash
# Run a bridge called cs1 which accepts maximum of 8 stations.
python3 bridge.py cs1 8

# Run a bridge called cs2 which accepts maximum of 8 stations.
python3 bridge.py cs2 8

# Run a bridge called cs3 which accepts maximum of 8 stations.
python3 bridge.py cs3 8
```

# Stations.
interface file is used to connect to bridges.

```bash
# Run station Acs1
python3 station.py -no ifaces/ifaces.a rtables/rtable.a hosts

# Run station B
python3 station.py -no ifaces/ifaces.b rtables/rtable.b hosts

# Run station C
python3 station.py -no ifaces/ifaces.c rtables/rtable.c hosts

# Run station D
python3 station.py -no ifaces/ifaces.d rtables/rtable.d hosts

# Run station E
python3 station.py -no ifaces/ifaces.e rtables/rtable.e hosts
```

# Routers
```bash
# Run router R1
python3 station.py -route ifaces/ifaces.r1 rtables/rtable.r1 hosts

# Run router R2
python3 station.py -route ifaces/ifaces.r2 rtables/rtable.r2 hosts
```

```
network-emulator
├─ LICENSE
├─ README.md
├─ bridge.py
├─ bridge_functions.py
├─ hosts
├─ ifaces
│  ├─ ifaces.a
│  ├─ ifaces.b
│  ├─ ifaces.c
│  ├─ ifaces.d
│  ├─ ifaces.e
│  ├─ ifaces.r1
│  ├─ ifaces.r2
│  └─ ifaces.r3
├─ learning
│  └─ threads_interrupt.py
├─ project-hierarchy.txt
├─ rtables
│  ├─ rtable.a
│  ├─ rtable.b
│  ├─ rtable.c
│  ├─ rtable.d
│  ├─ rtable.e
│  ├─ rtable.r1
│  ├─ rtable.r2
│  └─ rtable.r3
├─ station.py
└─ station_functions.py

```





PS1="> "