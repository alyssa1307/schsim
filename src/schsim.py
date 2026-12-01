import argparse
import csv
from collections import deque

# Stores information about each process
class Process:
    def __init__(self, name, arrival, service):
        self.name = name
        self.arrival = arrival
        self.service = service
        self.remaining = service
        self.start = None
        self.finish = None
        self.waiting = 0


# Reads process information from the CSV file
def read_processes(filename):
    processes = []

    with open(filename, "r", newline="") as file:
        reader = csv.reader(file)

        for row in reader:
            if not row or row[0].strip() == "":
                continue

            name = row[0].strip()
            arrival = int(row[1])
            service = int(row[2])

            process = Process(name, arrival, service)
            processes.append(process)

    return processes


# First-Come-First-Served scheduling
def first_come_first_served(processes):
    current_time = 0

    # Sort processes by arrival time
    processes.sort(key=lambda p: p.arrival)

    for process in processes:
        # Move the clock forward if no process has arrived
        if current_time < process.arrival:
            current_time = process.arrival

        # Record when the process starts
        process.start = current_time

        # Run the process until it finishes
        current_time += process.service
        process.remaining = 0

        # Save the finish time and waiting time
        process.finish = current_time
        process.waiting = process.start - process.arrival

    return processes


# Shortest Process Next scheduling
def shortest_process_next(processes):
    current_time = 0
    completed = []
    ready = processes.copy()

    while ready:
        # Find processes that have already arrived
        available = [
            p for p in ready
            if p.arrival <= current_time
        ]

        # Move the clock if no process is available
        if not available:
            current_time = min(p.arrival for p in ready)
            continue

        # Choose the process with the shortest service time
        process = min(available, key=lambda p: p.service)

        process.start = current_time
        current_time += process.service
        process.remaining = 0
        process.finish = current_time
        process.waiting = process.start - process.arrival

        completed.append(process)
        ready.remove(process)

    return completed


# Round Robin scheduling
def round_robin(processes, quantum=2):
    if quantum < 1:
        raise ValueError("Quantum must be at least 1")

    current_time = 0
    completed = []
    ready = deque()

    # Sort processes by arrival time
    arrivals = sorted(processes, key=lambda p: p.arrival)
    next_arrival = 0

    while len(completed) < len(processes):

        # Add new processes to the Ready Queue
        while (next_arrival < len(arrivals)
               and arrivals[next_arrival].arrival <= current_time):
            ready.append(arrivals[next_arrival])
            next_arrival += 1

        # Move clock forward if nothing is ready
        if not ready:
            current_time += 1
            continue

        # Select the next process
        process = ready.popleft()

        if process.start is None:
            process.start = current_time

        # Run the process for its allowed CPU time
        run_time = min(quantum, process.remaining)
        current_time += run_time
        process.remaining -= run_time

        # Add processes that arrived during execution
        while (next_arrival < len(arrivals)
               and arrivals[next_arrival].arrival <= current_time):
            ready.append(arrivals[next_arrival])
            next_arrival += 1

        if process.remaining == 0:
            process.finish = current_time
            process.waiting = (
                process.finish - process.arrival - process.service
            )
            completed.append(process)
        else:
            # Return unfinished process to the Ready Queue
            ready.append(process)

    return completed


# Shortest Remaining Time scheduling
def shortest_remaining_time(processes):
    current_time = 0
    completed = []

    while len(completed) < len(processes):

        # Find processes that are ready and unfinished
        ready = [
            p for p in processes
            if p.arrival <= current_time and p.remaining > 0
        ]

        # Move the clock if no process is ready
        if not ready:
            current_time += 1
            continue

        # Choose the process with the least remaining time
        process = min(ready, key=lambda p: p.remaining)

        if process.start is None:
            process.start = current_time

        # Run the selected process for one CPU cycle
        process.remaining -= 1
        current_time += 1

        # Save completed processes
        if process.remaining == 0:
            process.finish = current_time
            process.waiting = (
                process.finish - process.arrival - process.service
            )
            completed.append(process)

    return completed


# Manages the CPU and process queues
class Scheduler:
    def __init__(self, processes, scheduler_type="FF", quantum=2):
        self.clock = 0
        self.scheduler_type = scheduler_type
        self.quantum = quantum
        self.quantum_used = 0

        if quantum < 1:
            raise ValueError("Quantum must be at least 1")


        # Processes waiting to arrive
        self.arrival_queue = sorted(
            processes, key=lambda p: p.arrival
        )

        # Processes waiting for CPU time
        self.ready_queue = []

        # Process currently using the CPU
        self.cpu = None

        # Processes waiting for I/O
        self.io_wait_queue = []

        # Processes that have finished
        self.finish_queue = []
   
   
    # Chooses the next process from the Ready Queue
    def select(self):
        if not self.ready_queue:
            return None

        # FF and RR take the first process in line
        if self.scheduler_type in ("FF", "RR"):
            return self.ready_queue.pop(0)

        # SP chooses the process with the shortest service time
        elif self.scheduler_type == "SP":
            process = min(
                self.ready_queue,
                key=lambda p: p.service
            )
            self.ready_queue.remove(process)
            return process

        # SR chooses the process with the shortest remaining time
        elif self.scheduler_type == "SR":
            process = min(
                self.ready_queue,
                key=lambda p: p.remaining
            )
            self.ready_queue.remove(process)
            return process

        raise ValueError("Scheduler not supported yet")


    # Advances the simulation by one CPU cycle
    def tick(self):



        # Move arriving processes into the Ready Queue
        while (self.arrival_queue and
               self.arrival_queue[0].arrival <= self.clock):
            process = self.arrival_queue.pop(0)
            self.ready_queue.append(process)


      # Check if SR should switch to a shorter process
        if (self.scheduler_type == "SR"
                and self.cpu is not None
                and self.ready_queue):

            shortest = min(
                self.ready_queue,
                key=lambda p: p.remaining
            )

            if shortest.remaining < self.cpu.remaining:
                self.ready_queue.append(self.cpu)
                self.cpu = None


        # Select a process if the CPU is empty
        if self.cpu is None:
            self.cpu = self.select()
            self.quantum_used = 0

            if self.cpu is not None and self.cpu.start is None:
                self.cpu.start = self.clock

        # Count waiting time for ready processes
        for process in self.ready_queue:
            process.waiting += 1

        # Run the selected process for one CPU cycle
        if self.cpu is not None:
            self.cpu.remaining -= 1

            if self.scheduler_type == "RR":
                self.quantum_used += 1

        # Move the clock forward
        self.clock += 1

        # Add processes that arrived at the new clock time
        # before checking whether Round Robin should switch
        while (self.arrival_queue and
               self.arrival_queue[0].arrival <= self.clock):
            process = self.arrival_queue.pop(0)
            self.ready_queue.append(process)

        # Check if the process is finished
        if self.cpu is not None and self.cpu.remaining == 0:
            self.cpu.finish = self.clock
            self.finish_queue.append(self.cpu)
            self.cpu = None
            self.quantum_used = 0

        # Switch processes if the Round Robin quantum expires
        elif (self.scheduler_type == "RR"
              and self.cpu is not None
              and self.quantum_used >= self.quantum):

            if self.ready_queue:
                self.ready_queue.append(self.cpu)
                self.cpu = None
                self.quantum_used = 0



    # Runs the simulation until every process finishes
    def run(self):
        while (self.arrival_queue or
               self.ready_queue or
               self.cpu is not None or
               self.io_wait_queue):
            self.tick()

        return self.finish_queue

    # Displays the current queue information
    def show_queues(self):
        print("\nCPU Scheduler Queues:")
        print("Clock:", self.clock)
        print("Arrival:", [p.name for p in self.arrival_queue])
        print("Ready:", [p.name for p in self.ready_queue])
        print("CPU:", self.cpu.name if self.cpu else "Empty")
        print("I/O Wait:", [p.name for p in self.io_wait_queue])
        print("Finish:", [p.name for p in self.finish_queue])


# Displays the scheduling results
def show_results(title, processes):
    print("\n" + title)

    for process in processes:
        turnaround = process.finish - process.arrival
        normalized = turnaround / process.service

        print(
            process.name,
            "Start:", process.start,
            "Finish:", process.finish,
            "Turnaround:", turnaround,
            "Normalized:", f"{normalized:.2f}"
        )

# Writes the scheduling results to a CSV file
def write_output(filename, processes):
    total_turnaround = 0
    total_normalized = 0

    with open(filename, "w", newline="") as file:
        writer = csv.writer(file)

        for process in processes:
            turnaround = process.finish - process.arrival
            normalized = turnaround / process.service

            writer.writerow([
                process.name,
                process.arrival,
                process.service,
                process.start,
                process.finish,
                turnaround,
                f"{normalized:.2f}"
            ])

            total_turnaround += turnaround
            total_normalized += normalized

        if processes:
            count = len(processes)
            writer.writerow([
                f"{total_turnaround / count:.2f}",
                f"{total_normalized / count:.2f}"
            ])

# Reads options entered in the terminal
def parse_arguments():
    parser = argparse.ArgumentParser(
        description="CPU Scheduler Simulator"
    )

    parser.add_argument(
        "-s",
        choices=["FF", "RR", "SP", "SR"],
        default="FF",
        help="Scheduling algorithm"
    )

    parser.add_argument(
        "-q",
        type=int,
        default=2,
        help="Round Robin time quantum"
    )

    parser.add_argument(
        "input_file",
        help="Input CSV filename"
    )

    parser.add_argument(
        "output_file",
        help="Output CSV filename"
    )

    return parser.parse_args()


# Runs the scheduler using command-line options
def main():
    args = parse_arguments()

    # Read processes from the input file
    processes = read_processes(args.input_file)

    # Create the selected scheduler
    scheduler = Scheduler(
        processes,
        scheduler_type=args.s,
        quantum=args.q
    )

    # Run the simulation
    results = scheduler.run()

    # Display the results
    show_results(
        "Queue-Based " + args.s + " Results:",
        results
    )

    # Save the results to a CSV file
    write_output(args.output_file, results)

    print("\nSaved", args.output_file)



if __name__ == "__main__":
    main()

