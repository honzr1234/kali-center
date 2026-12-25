import subprocess
import threading
from typing import Callable

class CommandRunner:
    """Handles execution of system commands and provides real-time output."""
    
    @staticmethod
    def run_command(command: list, output_callback: Callable[[str], None], on_finished: Callable[[int, str], None]):
        """
        Executes a command and streams the output to a callback.
        :param command: List of command arguments (e.g., ["nmap", "-A", "192.168.1.1"])
        :param output_callback: Function to call with each line of output.
        :param on_finished: Function to call with (return_code, final_output).
        """
        def _execute():
            try:
                # Use bufsize=1 and universal_newlines=True for line-by-line streaming
                process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    shell=True,
                    text=True,
                    bufsize=1
                )
                
                full_output = []
                for line in process.stdout:
                    output_callback(line)
                    full_output.append(line)
                
                process.wait()
                on_finished(process.returncode, "".join(full_output))
            except Exception as e:
                on_finished(1, str(e))

        # Run in a separate thread so we don't freeze the GUI
        thread = threading.Thread(target=_execute)
        thread.start()
